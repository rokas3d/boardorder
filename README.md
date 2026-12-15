# boardorder

<img width="1920" height="1088" alt="boardorderIcon_001" src="https://github.com/user-attachments/assets/2fd0a894-ea02-4fe8-8288-3136793311c0" />

Blender add-on to help in planning out shots. Write a description of the shot and send it to ComfyUI to generate an image representing the shot.

[![video instructions](https://youtu.be/Eb6wkJTuZ8E/0.jpg)](https://youtu.be/Eb6wkJTuZ8E)

You need an instance of ComfyUI server running with z-image turbo installed. Follow the instructions here : https://github.com/Comfy-Org/ComfyUI . 

Tool will ask you for ComfyUI install location. You can point it using COMFYUI_LOCATION environment variable.

`COMFYUI_LOCATION=/path/to/instalation/ComfyUI`

In blender sequencer boardorder menu allows you to add shot description nodes. These nodes come with a unique three letter name for the shot. To describe the shot first you need to change one of the areas in blender into a text editor. Clicking "Edit Description" will put the shot description in the blenders text editor. Once you write up what would you want to see in the shot, click "Generate Storyboard" to send it to ComfyUI, generate it and bring it back into your timeline.

