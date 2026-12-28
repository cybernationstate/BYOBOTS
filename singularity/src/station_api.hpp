#pragma once
#include "runtime.hpp"
#include <httplib/httplib.h>
namespace singularity {
void defaults(byobots::J &);
std::shared_ptr<void> attach(byobots::Hub &, const byobots::J &,
                             httplib::Server &, std::string &,
                             const std::string &, const std::string &);
} // namespace singularity
