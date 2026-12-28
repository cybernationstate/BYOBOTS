#pragma once
#include "link.hpp"

namespace botchain {
struct Peer {
  Store &db;
  std::mutex &guard;
  std::atomic<bool> healthy{false};
  std::atomic<unsigned> ip{0}, rf{0}, pending{0};
  std::atomic<u64> height{0}, sessions{0};
  std::unique_ptr<TLS> tls;
  std::unique_ptr<File> listener;
  string radio;
  bool internet = false;
  bool standby_ip() {
    if (!db.follower || !rf.load()) return false;
    std::scoped_lock l(guard);
    for(auto &item:db.routes)if(item.second=='i')return false;
    return true;
  }
  std::jthread blocks, net, air;

  explicit Peer(Store &store, std::mutex &mutex) : db(store), guard(mutex) {}
  void update() {
    height = db.chain ? db.chain->height : 0;
    pending = db.pool.size();
  }
  // Both transports use this exact same request handler and disk store.
  string answer(const string &data, unsigned member) {
    Reader r{data};
    check(r.get(4) == "BCP1");
    auto network = r.get(32);
    auto h = r.num();
    auto tip = r.get(32);
    auto tx = r.part(180000), vote = r.part(2552);
    r.done();
    std::scoped_lock lock(guard);
    check(network == db.network().id() && h <= db.chain->height);
    if (h < db.chain->height)
      return "B" + load(db.block_file(h + 1), WEIGHT);
    check(tip == db.chain->tip, "diverging tips");
    if (!vote.empty()) {
      check(vote.size() > 32);
      db.accept_vote(member, vote.substr(0, 32), vote.substr(32), seconds());
      update();
      if (h < db.chain->height)
        return "B" + load(db.block_file(h + 1), WEIGHT);
    }
    string ack(32, 0);
    if (!tx.empty()) {
      auto offered = Tx::parse(tx);
      db.admit(offered);
      ack = offered.id();
      update();
    }
    if (db.proposal && !db.proposal->votes.contains(member)) {
      auto candidate = *db.proposal;
      candidate.votes = {{0, candidate.votes.at(0)}};
      return "P" + ack + candidate.wire();
    }
    return "S" + ack;
  }
  void follow(Session &s, bool wireless) {
    string vote;
    std::set<string> sent;
    while (!s.stop.stop_requested()) {
      if (!wireless && standby_ip()) return;
      string req, tx, tid;
      {
        std::scoped_lock lock(guard);
        req = "BCP1" + db.network().id() + le(db.chain->height) + db.chain->tip;
        for (auto &t : db.pool) {
          auto route = db.routes.at(t.id());
          if ((!wireless && route == 'a' && rf.load()) || (wireless && route == 'i') || (!wireless && route == 'r'))
            continue;
          if (!sent.contains(t.id())) {
            tx = t.wire();
            tid = t.id();
            break;
          }
        }
      }
      s.send_packet(req + field(tx) + field(vote));
      auto reply = s.receive(WEIGHT + 64);
      Reader r{reply};
      auto kind = r.get(1);
      vote.clear();
      if (kind == "B") {
        auto block = Block::parse(r.v);
        std::scoped_lock lock(guard);
        if (block.height == db.chain->height + 1)
          db.commit(block, seconds());
        else
          check(block.height <= db.chain->height &&
                Block::parse(load(db.block_file(block.height), WEIGHT)).id() ==
                    block.id());
        update();
        sent.clear();
        continue;
      }
      check(kind == "S" || kind == "P");
      auto ack = r.get(32);
      if (!tx.empty()) {
        check(ack == tid);
        sent.insert(tid);
      }
      if (kind == "P") {
        auto b = Block::parse(r.v);
        std::scoped_lock lock(guard);
        if (b.height == db.chain->height + 1)
          vote = b.id() + db.vote_for(b, seconds());
        continue;
      }
      r.done();
      for (int i = 0; i < (wireless ? 24 : 8) && !s.stop.stop_requested(); ++i)
        std::this_thread::sleep_for(100ms);
    }
  }
  void talk(int fd, std::stop_token stop, bool wireless) {
    Session s(*tls, fd, stop, db.follower);
    struct Connected {
      std::atomic<unsigned> &n;
      explicit Connected(std::atomic<unsigned> &x) : n(x) { n++; }
      ~Connected() { n--; }
    } connection(wireless ? rf : ip);
    sessions++;
    if (db.follower)
      follow(s, wireless);
    else
      while (!stop.stop_requested())
        s.send_packet(answer(s.receive(183000), s.peer));
  }
  template <class F> static void retry(std::stop_token stop, F work) {
    no_pipe_signal();
    while (!stop.stop_requested()) {
      try {
        work();
      } catch (const std::exception &) {
      }
      for (int i = 0; i < 8 && !stop.stop_requested(); i++)
        std::this_thread::sleep_for(100ms);
    }
  }
  void accept_loop(std::stop_token stop) {
    no_pipe_signal();
    struct Worker {
      std::shared_ptr<std::atomic<bool>> ended;
      std::jthread job;
    };
    vector<Worker> work;
    while (!stop.stop_requested()) {
      std::erase_if(work, [](auto &w) { return w.ended->load(); });
      if (!ready(listener->fd, POLLIN, 100))
        continue;
      auto fd =
          accept4(listener->fd, nullptr, nullptr, SOCK_CLOEXEC | SOCK_NONBLOCK);
      if (fd < 0)
        continue;
      if (work.size() >= 24) {
        close(fd);
        continue;
      }
      auto done = std::make_shared<std::atomic<bool>>(false);
      work.push_back(
          {done, std::jthread([this, fd, done](std::stop_token token) {
             File f(fd);
             try {
               talk(f.fd, token, false);
             } catch (const std::exception &) {
             }
             *done = true;
           })});
    }
    for (auto &w : work)
      w.job.request_stop();
  }
  void start(const Json &args, Board board = {}) {
    update();
    radio = args.value("bot-radio", "");
    internet = args.contains("peer-port");
    check(!args.contains("peer-host") || internet, "set --peer-port");
    check(!args.contains("peer-bind") || internet, "set --peer-port");
    if (!radio.empty() || internet || db.follower) {
      check(db.chain && db.network().members.size() > 1,
            "provision a fleet network first");
      check(!db.follower || internet || !radio.empty(),
            "configure a transport");
      tls = std::make_unique<TLS>(db);
    }
    if (!radio.empty()) {
      check(args.value("allow-data-radio", "") == "yes",
            "authorized private data link must be enabled");
      if (radio == "uart")
        check(bool(board.read) && bool(board.write),
              "enable --modem for RF-03");
      else {
        check(radio == "kiss", "use uart or kiss");
        port_of(args, "kiss-port");
        packet_radio::encode(args.at("kiss-from"), args.at("kiss-to"), "check");
      }
    }
    if (internet) {
      auto host = db.follower ? args.at("peer-host").get<string>()
                              : args.value("peer-bind", "127.0.0.1");
      auto addr = endpoint(host, port_of(args, "peer-port"));
      if (!db.follower)
        listener = std::make_unique<File>(tcp_open(addr, true));
      net = std::jthread([this, addr](std::stop_token stop) {
        if(db.follower && !radio.empty()){
          for(int i=0;i<450 && !stop.stop_requested() && !rf.load();++i)
            std::this_thread::sleep_for(100ms);
        }
        retry(stop, [&] {
          if (listener)
            accept_loop(stop);
          else if(!standby_ip()) {
            File f(tcp_open(addr, false, stop));
            talk(f.fd, stop, false);
          }
        });
      });
    }
    if (!radio.empty())
      air = std::jthread([this, board, args](std::stop_token stop) {
        retry(stop, [&] {
          AirStream stream(args, board, db.follower);
          talk(stream.local.fd, stop, true);
        });
      });
    blocks = std::jthread([this](std::stop_token stop) {
      while (!stop.stop_requested()) {
        try {
          std::scoped_lock lock(guard);
          if (!db.follower)
            db.produce(seconds());
          healthy = (!db.follower || rf.load() || ip.load());
          update();
        } catch (...) {
          healthy = false;
        }
        std::this_thread::sleep_for(200ms);
      }
    });
  }
  ~Peer() {
    blocks.request_stop();
    net.request_stop();
    air.request_stop();
  }
};
} // namespace botchain
