#pragma once
#include "common.hpp"
namespace byobots {
// Create an API-format ComfyUI graph. Do not submit or play music on startup.
inline J ace_graph(const J &request) {
  auto caption = request.at("caption").get<string>();
  require(!caption.empty() && caption.size() <= 3000);
  int seconds = request.value("seconds", 30), seed = request.value("seed", 815);
  require(seconds >= 5 && seconds <= 300 && seed >= 0);
  J graph;
  auto node = [&](string id, string name, J inputs) {
    graph[id] = {{"class_type", name}, {"inputs", inputs}};
  };
  auto edge = [](string id, int n = 0) { return J::array({id, n}); };
  node("1", "AceFlashLoaderCppQ4",
       {{"ckpt_name", "ace_music_v1_flash_int8_convrot.safetensors"},
        {"gguf", "lm-Q4_K_M.gguf"}});
  node("7", "TextEncodeAceMusicFlash",
       {{"clip", edge("1", 1)},
        {"caption", caption},
        {"lyrics", "[Instrumental]"},
        {"duration", seconds},
        {"seed", seed},
        {"use_abc", false},
        {"plan_mode", "generate"},
        {"plan_mode.plan_temperature", 1.},
        {"plan_mode.plan_top_k", 30},
        {"plan_mode.plan_top_p", .9},
        {"plan_mode.plan_repetition_penalty", 1.},
        {"plan_mode.plan_penalty_window", 0},
        {"abc", ""},
        {"music_temperature", 1.},
        {"music_top_k", 100},
        {"music_top_p", .95},
        {"music_repetition_penalty", 1.2},
        {"music_penalty_window", 50},
        {"abc_temperature", .7},
        {"abc_top_k", 30},
        {"abc_top_p", .9},
        {"abc_repetition_penalty", 1.005},
        {"abc_penalty_window", 100},
        {"loop_depth", 2}});
  node("8", "EmptyAceMusicFlashLatentAudio",
       {{"seconds", edge("7", 1)}, {"batch_size", 1}});
  node("9", "ConditioningZeroOut", {{"conditioning", edge("7")}});
  node("10", "KSampler",
       {{"model", edge("1")},
        {"seed", seed},
        {"steps", 15},
        {"cfg", 1.0},
        {"sampler_name", "ab3"},
        {"scheduler", "simple"},
        {"positive", edge("7")},
        {"negative", edge("9")},
        {"latent_image", edge("8")},
        {"denoise", 1.}});
  node("11", "VAEDecodeAudio",
       {{"samples", edge("10")}, {"vae", edge("1", 2)}});
  node("13", "SaveAudio",
       {{"audio", edge("11")}, {"filename_prefix", "audio/BYOBOTS"}});
  return {{"prompt", graph}};
}
} // namespace byobots
