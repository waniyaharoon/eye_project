Eye Within Words

A generative art piece written in Python with pygame. The whole image is made of text. The eyelids are drawn with words, and the white of the eye is rows of bright text on a dim field of text that covers the screen. The iris is rings of words that shift from teal to violet-blue.

The eye follows a scripted sequence, and it never blinks. It starts from black and fades in, glances to the side, then zooms into the iris with a smeared motion blur. After a slow wander through the close-up, it pulls back out and repeats, looking in a new direction each time.

Features
Everything in one file, with no image assets
Smooth zoom camera with motion blur
Rotating iris rings, a glint, and a pupil that moves slightly more than the iris, so it looks 3D
Resizable window and fullscreen mode
Optional mouse mode, where the eye follows your cursor and the scroll wheel zooms
Run it
pip install pygame
python main.py
Controls
Key	Action
F / F11	Fullscreen on/off
M	Switch between the scripted movie and mouse control
ESC / Q	Quit
Settings

At the top of main.py you can change:

ZOOM_IN: how close the camera gets to the iris
IRIS_HUES: the iris colour range
PHRASES and SHORT: the words the eye is made of
SS: set to 1 if it starts slowly or runs choppy