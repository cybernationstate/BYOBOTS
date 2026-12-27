#include "common.hpp"
#include <llama.h>
namespace byobots {
J generate(const fs::path &root, const J &req) {
  static std::mutex m;
  std::unique_lock guard(m, std::try_to_lock);
  require(guard.owns_lock(), "Qwen busy");
  string text = req.at("prompt");
  require(!text.empty() && text.size() <= 4096, "prompt size");
  auto path = root / "weights/Qwen2.5-Omni-3B-Q4_K_M.gguf";
  require(fs::is_regular_file(path) && fs::file_size(path) == 2104932384ULL,
          "Install Qwen Q4_K_M first");
  static bool initialized = []() {
    llama_backend_init();
    return true;
  }();
  (void)initialized;
  auto options = llama_model_default_params();
  options.n_gpu_layers = 0;
  std::unique_ptr<llama_model, decltype(&llama_model_free)> model(
      llama_model_load_from_file(path.string().c_str(), options),
      llama_model_free);
  require(bool(model), "Qwen GGUF load failed");
  auto vocab = llama_model_get_vocab(model.get());
  string msg = "<|im_start|>system\nYou are a concise robot companion. Reply "
               "in plain text.<|im_end|>\n<|im_start|>user\n" +
               text + "<|im_end|>\n<|im_start|>assistant\n";
  vector<llama_token> toks(2048);
  int length = llama_tokenize(vocab, msg.data(), msg.size(), toks.data(),
                              toks.size(), true, true);
  require(length > 0 && length < 1536, "shorten prompt");
  auto config = llama_context_default_params();
  config.n_ctx = 2048;
  config.n_batch = 2048;
  config.n_threads = 2;
  config.n_threads_batch = 2;
  std::unique_ptr<llama_context, decltype(&llama_free)> ctx(
      llama_init_from_model(model.get(), config), llama_free);
  require(bool(ctx), "Qwen context");
  std::unique_ptr<llama_sampler, decltype(&llama_sampler_free)> sampler(
      llama_sampler_init_greedy(), llama_sampler_free);
  auto batch = llama_batch_get_one(toks.data(), length);
  string result;
  int count = 0, limit = std::clamp(req.value("tokens", 80), 1, 256);
  llama_token token = 0;
  for (; count < limit; count++) {
    require(llama_decode(ctx.get(), batch) == 0, "Qwen decode");
    token = llama_sampler_sample(sampler.get(), ctx.get(), -1);
    if (llama_vocab_is_eog(vocab, token))
      break;
    char buf[1024];
    int n = llama_token_to_piece(vocab, token, buf, sizeof buf, 0, false);
    require(n >= 0);
    result.append(buf, n);
    batch = llama_batch_get_one(&token, 1);
  }
  return {{"reply", J::parse(J(result).dump(-1, ' ', false,
                                            J::error_handler_t::replace))},
          {"tokens", count},
          {"actuation", false}};
}
} // namespace byobots
