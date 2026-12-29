import subprocess, sys, os
os.environ["PYTORCH_CUDA_ALLOC_CONF"]="expandable_segments:True"
print("STAGE install", flush=True)
subprocess.run([sys.executable,"-m","pip","install","-q","diffusers>=0.35.0","transformers","accelerate"],check=True)
import torch
print("torch",torch.__version__,"cuda",torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no-gpu", flush=True)
from diffusers import WanPipeline
from diffusers.utils import export_to_video
print("STAGE loading memory-saving", flush=True)
pipe = WanPipeline.from_pretrained("Wan-AI/Wan2.2-TI2V-5B-Diffusers", torch_dtype=torch.float16)
pipe.enable_sequential_cpu_offload()
try: pipe.vae.enable_tiling()
except Exception as e: print("vae tiling", e)
try: pipe.vae.enable_slicing()
except Exception as e: print("vae slicing", e)
prompt = ("Ultra photorealistic cinematic macro video, Veo-quality, sharp crystal detail, extreme close-up, 45 degree top-down fixed locked camera. "
"A transparent red crystal strawberry in its exact true strawberry shape fills 80 percent of the frame on a dark wood board. "
"The whole fruit is glossy crystal glass, crystal-clear, never cloudy, never jelly, never real fruit flesh. Inside is the same red crystal material with crystal seeds carved inside. "
"A large wide shiny steel chef knife blade enters diagonally from top-left, tip at center, held by one hand mostly cropped out. "
"Only fingertips of the same person's other hand enter from top-right holding the stem. Exactly two hands, opposite corners, no third hand. "
"The knife cuts slowly straight down through the exact center. The two crystal halves separate and tilt toward camera showing same red crystal inside. "
"Dark background, no visible light source, board strip at bottom. Smooth motion, no flicker, no morphing.")
negative = "cloudy, jelly, real fruit flesh, white interior, extra hands, third hand, extra fingers, thin knife, visible light, blurry, morphing, flicker, cartoon, low quality"
print("SETTINGS height=832 width=480 frames=97 fps=16 duration=6.06s steps=30", flush=True)
video = pipe(prompt=prompt, negative_prompt=negative, height=832, width=480, num_frames=97, guidance_scale=5.0, num_inference_steps=30).frames[0]
print("STAGE saving", flush=True)
export_to_video(video, "/kaggle/working/wan_crystal_strawberry.mp4", fps=16)
print("DONE", flush=True)
