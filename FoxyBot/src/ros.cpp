#include "runtime.hpp"
#include <geometry_msgs/msg/twist.hpp>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/joint_state.hpp>
#include <std_msgs/msg/string.hpp>
using namespace byobots;
using Text = std_msgs::msg::String;
using Twist = geometry_msgs::msg::Twist;
using Joint = sensor_msgs::msg::JointState;
class Controller : public rclcpp::Node {
  Hub &hub;
  rclcpp::Subscription<Text>::SharedPtr command;
  rclcpp::Subscription<Twist>::SharedPtr drive;
  rclcpp::Subscription<Joint>::SharedPtr motion;
  rclcpp::Publisher<Text>::SharedPtr status, ledger_status;
  rclcpp::TimerBase::SharedPtr ledger_timer;
  rclcpp::Publisher<Joint>::SharedPtr joints;
  rclcpp::TimerBase::SharedPtr timer;
  vector<string> names;
  V frame;
  void request(J j) {
    try {
      auto reply = hub.call(j, "ros");
      if (!reply.contains("v")) {
        Text t;
        t.data = reply.dump();
        status->publish(t);
      }
    } catch (const std::exception &e) {
      RCLCPP_WARN(get_logger(), "%s", e.what());
    }
  }

public:
  Controller(Hub &h) : Node("byobots"), hub(h) {
    names = read(hub.root / "assets/axes.json")
                .at(hub.bot.type)
                .get<vector<string>>();
    frame.resize(names.size());
    auto q = rclcpp::QoS(1).durability_volatile();
    command =
        create_subscription<Text>("byobots/command", q, [this](const Text &m) {
          try {
            auto j = J::parse(m.data);
            if (j.at("op") == "manual" || j.at("op") == "stop")
              std::fill(frame.begin(), frame.end(), 0);
            request(j);
          } catch (...) {
            RCLCPP_WARN(get_logger(), "bad command");
          }
        });
    drive =
        create_subscription<Twist>("byobots/cmd_vel", q, [this](const Twist &t) {
          frame.assign(names.size(), 0);
          frame[0] = t.linear.x;
          frame[1] = -t.linear.y;
          frame[2] = -t.angular.z;
          frame[3] = t.linear.z;
          request({{"op", "frame"}, {"axes", frame}});
        });
    motion =
        create_subscription<Joint>("byobots/axes", q, [this](const Joint &cmd) {
          if (cmd.name.size() != cmd.position.size())
            return;
          V next(names.size());
          for (unsigned i = 0; i < cmd.name.size(); i++) {
            auto it = std::find(names.begin(), names.end(), cmd.name[i]);
            if (it == names.end())
              return;
            next[it - names.begin()] = cmd.position[i];
          }
          request({{"op", "frame"}, {"axes", next}});
        });
    status = create_publisher<Text>("byobots/status", q);
    ledger_status = create_publisher<Text>("byobots/botchain/status", q);
    ledger_timer = create_wall_timer(std::chrono::seconds(1), [this]() {
      if (!hub.ledger_enabled.load()) return;
      Text t;
      t.data = J{{"network", "botchain"}, {"height", hub.ledger_height.load()},
                 {"pending", hub.ledger_pending.load()}, {"healthy", hub.ledger_ok.load()}}.dump();
      ledger_status->publish(t);
    });
    joints = create_publisher<Joint>("byobots/normalized_output", q);
    timer = create_wall_timer(std::chrono::milliseconds(50), [this]() {
      auto s = hub.call({{"op", "state"}}, "ros");
      Text t;
      t.data = s.dump();
      status->publish(t);
      Joint j;
      j.header.stamp = now();
      j.name = names;
      V v = s.at("v").get<V>();
      j.position.assign(v.begin() + 10, v.begin() + 10 + names.size());
      joints->publish(j);
    });
  }
};
int main(int argc, char **argv) {
  rclcpp::init(argc, argv);
  int result = 0;
  auto root = fs::current_path();
  Hub h(root, read(root / "product.json").at("profile"));
  auto node = std::make_shared<Controller>(h);
  std::atomic<bool> go{true};
  std::thread clock([&]() {
    auto t = std::chrono::steady_clock::now();
    while (go) {
      std::this_thread::sleep_for(std::chrono::milliseconds(10));
      auto n = std::chrono::steady_clock::now();
      h.tick(std::chrono::duration<double>(n - t).count());
      t = n;
    }
  });
  if (argc >= 2 && string(argv[1]) == "--smoke") {
    auto tx = node->create_publisher<Text>("byobots/command", 1);
    auto vel = node->create_publisher<Twist>("byobots/cmd_vel", 1);
    double observed = 0;
    auto rx =
        node->create_subscription<Text>("byobots/status", 1, [&](const Text &t) {
          observed = J::parse(t.data)["v"][1];
        });
    for (int i = 0; i < 100; i++) {
      if (i < 50) {
        Text t;
        t.data = R"({"op":"manual"})";
        tx->publish(t);
      } else {
        Twist t;
        t.linear.x = .55;
        t.linear.z = .5;
        vel->publish(t);
      }
      rclcpp::spin_some(node);
      std::this_thread::sleep_for(std::chrono::milliseconds(15));
    }
    std::this_thread::sleep_for(std::chrono::milliseconds(520));
    auto s = h.call({{"op", "state"}}, "ros");
    std::cout << "Feedback y=" << observed << " mode=" << s.at("mode")
              << std::endl;
    go = false;
    clock.join();
    rclcpp::shutdown();
    return !(observed > 0 && s.at("mode") == 0);
  }
  if (argc >= 2 && string(argv[1]) == "--console") {
    std::thread ros([&] {
      rclcpp::spin(node);
      h.shutdown_requested = true;
    });
    J a = J::object();
    for (int i = 2; i + 1 < argc; i += 2) {
      string k = argv[i];
      if (k.starts_with("--"))
        a[k.substr(2)] = argv[i + 1];
    }
    try {
      result = serve(h, a);
    } catch (const std::exception &e) {
      result = 2;
      std::cerr << e.what() << std::endl;
    }
    if (rclcpp::ok())
      rclcpp::shutdown();
    ros.join();
  } else
    rclcpp::spin(node);
  go = false;
  clock.join();
  if (rclcpp::ok())
    rclcpp::shutdown();
  return result;
}
