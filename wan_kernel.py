import subprocess, sys
print("STAGE install", flush=True)
subprocess.run([sys.executable,"-m","pip","install","-q","diffusers>=0.35.0","transformers","accelerate"],check=True)
import torch
print("torch",torch.__version__,"cuda",torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no-gpu", flush=True)
from diffusers import WanPipeline
from diffusers.utils import export_to_video
print("STAGE loading", flush=True)
pipe = WanPipeline.from_pretrained("Wan-AI/Wan2.2-TI2V-5B-Diffusers", torch_dtype=torch.float16)
pipe.enable_model_cpu_offload()
prompt = ("Extreme close-up, 45 degree top-down fixed camera, a transparent red crystal strawberry in true strawberry shape filling most of the frame on a dark wood board, crystal-clear glossy glass, never cloudy, seeds carved in same red crystal inside. A large wide shiny chef knife blade enters from top-left, tip at center, cuts straight down through the center. Fingertips from top-right hold the stem. Only two hands, opposite corners. Halves separate along cut and tilt toward camera showing crystal seeds. Dark background, no visible light source. Photorealistic vertical video.")
print("STAGE generating", flush=True)
video = pipe(prompt=prompt, height=832, width=480, num_frames=33, guidance_scale=5.0).frames[0]
print("STAGE saving", flush=True)
export_to_video(video, "/kaggle/working/wan_crystal_strawberry.mp4", fps=16)
print("DONE", flush=True)
