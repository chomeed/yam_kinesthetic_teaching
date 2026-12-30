#!/usr/bin/env bash
# Downloads the YAM arm model used by ./gripper view. It is not ours to redistribute.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
repo=https://raw.githubusercontent.com/srl-snu/SRL_YAM/e803978d5f400cf23a4bb2ae84bdf29972ff6f8b
model=$repo/assets/isaaclab_assets/data/Robots/YAM/yam_ultra_linear_d405
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
get() { curl -fsSL --retry 2 --create-dirs -o "$tmp/$1" "$2"; }
get LICENSE "$repo/LICENSE"
get yam.urdf "$model/yam_ultra_linear_d405.urdf"
for mesh in d405_wrist_linear_4310 linear_gripper linear_tip_left linear_tip_right ultra_base \
            ultra_link1 ultra_link2_black ultra_link2_white ultra_link3_black ultra_link3_white \
            ultra_link4 ultra_link5; do
  get "meshes/$mesh.stl" "$model/meshes/$mesh.stl"
done
mkdir -p yam
cp -r "$tmp"/. yam/
echo "Saved to software/yam. See yam/LICENSE before sharing it."
