"""Memory-map GenD's vision encoder and normalized linear probe from the pinned checkpoint."""
from functools import lru_cache
import subprocess
from .settings import MODEL, ROOT

@lru_cache(maxsize=1)
def load(device):
    import torch
    from safetensors.torch import load_file
    from transformers import CLIPVisionConfig, CLIPVisionModel
    if not MODEL.exists():
        subprocess.run([str(ROOT / "scripts/model_setup.sh")], check=True)
    state = load_file(str(MODEL))
    config = CLIPVisionConfig(hidden_size=1024, intermediate_size=4096, num_hidden_layers=24,
                              num_attention_heads=16, patch_size=14, hidden_act="quick_gelu")
    with torch.device("meta"):
        vision = CLIPVisionModel(config)
        probe = torch.nn.Linear(1024, 2)
    vision.load_state_dict({k.removeprefix("feature_extractor."): v for k,v in state.items()
                            if k.startswith("feature_extractor.vision_model.")}, assign=True)
    probe.load_state_dict({k.removeprefix("model.linear."): v for k,v in state.items()
                           if k.startswith("model.linear.")}, assign=True)
    embeddings = vision.vision_model.embeddings
    embeddings.position_ids = torch.arange(embeddings.num_positions).expand((1, -1))
    return vision.eval().to(device), probe.eval().to(device)

def score(images, device):
    import torch
    from torch.nn.functional import normalize
    model, head = load(device)
    with torch.inference_mode():
        x = torch.from_numpy(images).permute(0,3,1,2).to(device, dtype=torch.float32) / 255
        mean = x.new_tensor([.48145466,.4578275,.40821073])[None,:,None,None]
        std = x.new_tensor([.26862954,.26130258,.27577711])[None,:,None,None]
        features = model((x - mean) / std).pooler_output
        return head(normalize(features, dim=1)).softmax(-1)[:,1].cpu().tolist()
