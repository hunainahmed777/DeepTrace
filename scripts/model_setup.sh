#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models
fetch() {
  local destination=$1 url=$2 checksum=$3
  if [[ -f "$destination" ]] && echo "$checksum  $destination" | sha256sum --status -c; then return; fi
  curl -fLsS --retry 3 -C - -o "$destination.part" "$url"
  echo "$checksum  $destination.part" | sha256sum -c
  mv "$destination.part" "$destination"
}
fetch models/retinaface.py https://raw.githubusercontent.com/yermandy/GenD/387a42266dd385fbe8f7626c5d3aa03eea3bfaab/src/retinaface.py 5a9f6232c672b0869c42b7798442ec5405cfaea8fc673635d818382a922fd567
fetch models/face.onnx https://huggingface.co/datasets/theanhntp/Liblib/resolve/ae4357741af379482690fe3e0f2fa6fd32ba33b4/insightface/models/buffalo_l/det_10g.onnx 5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91
fetch models/gend.safetensors https://huggingface.co/yermandy/GenD_CLIP_L_14/resolve/891ce014a0308386c4d7d25b3dcf436a22db5504/model.safetensors d76f0bdfd74a29fe1b1c1b84a80ac92486993e426878e8c7a3944281fbb96833
