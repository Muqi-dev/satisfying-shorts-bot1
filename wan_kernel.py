import torch
from diffusers import WanPipeline
from diffusers.utils import export_to_video
pipe = WanPipeline.from_pretrained("Wan-AI/Wan2.2-TI2V-5B-Diffusers", torch_dtype=torch.float16)
pipe.enable_model_cpu_offload()
prompt = ("Close-up macro shot, fixed camera, dark black studio background with strong backlight, "
"a transparent red crystal strawberry in its true strawberry shape on a dark slate board, crystal-clear glossy glass, "
"never cloudy, never jelly, seeds carved in the same red crystal visible inside. One hand with neat manicured nails holds it steady, "
"the other hand holds a large wide shiny steel chef knife that cuts straight down through the center in one smooth motion. "
"The two halves separate along the cut line and tilt slightly toward the camera showing the crystal seeds inside. Photorealistic, vertical video.")
video = pipe(prompt=prompt, height=832, width=480, num_frames=49, guidance_scale=5.0).frames[0]
export_to_video(video, "/kaggle/working/wan_crystal_strawberry.mp4", fps=16)
print("DONE")
