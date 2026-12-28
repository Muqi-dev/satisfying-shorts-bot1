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
prompt = ("Ultra photorealistic cinematic macro video, Veo-quality, sharp crystal detail, extreme close-up, 45 degree top-down fixed locked camera. "
"A transparent red crystal strawberry in its exact true strawberry shape fills 80 percent of the frame on a dark wood board. "
"The whole fruit is glossy crystal glass, crystal-clear, never cloudy, never jelly, never real fruit flesh. Inside is the same red crystal material with crystal seeds carved inside, visible through the glass. "
"A large wide shiny steel chef knife blade enters diagonally from the top-left corner, tip at the center, held by one hand mostly cropped out of frame. "
"Only fingertips of the same person's other hand enter from top-right holding the stem. Exactly two hands, opposite corners, no third hand, no extra fingers. "
"The knife cuts slowly straight down through the exact center in one smooth motion. The two crystal halves separate along the cut line and tilt toward camera, showing the same red crystal inside with crystal seeds, sparkling reflections. "
"Dark background, no visible light source, no light shining into camera, table board strip at bottom. Smooth motion, no flicker, no morphing, high detail.")
negative = "cloudy, jelly, real fruit flesh, white interior, extra hands, third hand, extra fingers, thin knife, visible light, lamp, blurry, morphing, flicker, cartoon, low quality"
print("STAGE generating 6s+", flush=True)
video = pipe(prompt=prompt, negative_prompt=negative, height=1280, width=720, num_frames=97, guidance_scale=5.0, num_inference_steps=40).frames[0]
print("STAGE saving", flush=True)
export_to_video(video, "/kaggle/working/wan_crystal_strawberry.mp4", fps=16)
print("DONE", flush=True)
