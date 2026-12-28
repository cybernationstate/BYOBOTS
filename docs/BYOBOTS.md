# Upgrading to BYOBOTS™ · Build Your Own Bots

## Update the checkout

Stop running hosts. Back up local changes and private robot state outside the checkout. In a clone of the renamed repository, check the remote first. If `origin` points to the previous project, use these commands.

```sh
git remote set-url origin https://github.com/cybernationstate/BYOBOTS.git
git fetch origin feature/the-singularity
git switch feature/the-singularity
git pull --ff-only origin feature/the-singularity
python3 restore.py
python3 restore.py --check
```

On Windows, use `py -3` in place of `python3`. If you renamed the local repository directory, configure CMake in a fresh build directory. Repository-relative paths in the old CMake cache can still point at the previous directory.

## Start the new applications

Open the updated `Console.html` in any product folder for an offline preview. Replace older downloaded copies, including ones saved to a phone. For the installed version, use the product's `install.sh` or `Install.cmd` and update any shortcuts. Use `run.sh`, `ros.sh` or `Start.cmd` to avoid hard-coding executable paths.

| Component | Current name or location |
| --- | --- |
| Linux | `bin/linux/byobots` under each product, default installation under `~/.local/opt/byobots/` |
| Windows | `bin/windows/BYOBOTS.exe`, default installation under `%LOCALAPPDATA%\BYOBOTS\` |
| ROS 2 Jazzy | Package and node `byobots`, executable `byobots_ros` |
| Build options | `BYOBOTS_ROS2`, `BYOBOTS_TLS`, `BYOBOTS_GGUF`, `BYOBOTS_BOTCHAIN`, `BYOBOTS_RELEASE_TESTS` |
| Remote inference | `BYOBOTS_API_ORIGIN`, `BYOBOTS_API_MODEL`, `BYOBOTS_API_KEY` |
| MCP | Server name `byobots`. The `--mcp` argument and `/mcp` endpoint still work. |
| Data radio | Remove any old remote status probe. Use the [integrated station](../singularity/README.md) on the robot. |

The new program names leave existing binaries alone. Keep only one host on the active port. Re-pair at the private address printed by the new host. Reconfigure all three inference variables together. The host reads the previous variable group only if all new variables are absent. This keeps an earlier credential from following a changed endpoint.

## ROS 2 topics

Change the topic prefix from `/sota/` to `/byobots/` in launch files and subscribers. The suffixes remain `command`, `cmd_vel`, `axes`, `status`, `normalized_output` and `botchain/status`. An existing subscriber can remap its input, for example `--ros-args -r /sota/status:=/byobots/status`. No duplicate command subscribers are enabled by default. The radio retains its existing frame prefix for interoperability. Profile numbers, control axes and the emergency stop behavior are unchanged by this rename.

## Keep an existing wallet

Use the same user account, `XDG_DATA_HOME`, product and `BC_INSTANCE` as before. Do not enroll the same robot again. New state lives under `${XDG_DATA_HOME:-$HOME/.local/share}/byobots/botchain/<product>-<instance>`. The default instance is `one`.

The [launcher](../botchain/run.sh) checks the previous data root as well as both generations of product names. It uses an existing directory in place without copying keys. If more than one location exists, it stops before building or opening a wallet. Keep both backups and verify the intended robot identity offline before resolving the conflict. Keep private keys and pairing codes outside Git.

Historical R3 files and third-party notices retain their source names. [Build and verification commands](Ground-models.md#verify-the-build) cover the current products.
