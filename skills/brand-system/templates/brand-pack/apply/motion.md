# GIFs and video

Usually made by drawing frames in HTML/canvas or code and encoding with ffmpeg or Pillow.

1. Build each frame with the web rules (`apply/web.md`): same CSS variables, fonts and logo files.
2. **GIF palette:** GIFs hold 256 colours. Build the palette with the brand colours locked in (e.g. ffmpeg `palettegen` with `reserve_transparent=0`, or seed Pillow's palette with the brand hex values) so the brand colours stay exact. Avoid gradients; they band.
3. Fonts must be installed or loaded in the rendering environment before capturing frames. Otherwise the fallback gets baked into the pixels.
4. Motion: calm by default (ease-out, 200–400 ms for UI-style moves). The brand has no motion rules yet unless the summary lists them, so don't invent signature animations.
5. Logo: hold it still, at or above minimum size. Don't distort or spin it unless the brand defines a logo animation.
6. Dark frames use the dark theme and the negative logo; never place the full-colour logo on a dark frame.
