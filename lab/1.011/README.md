# Lumeo Sans 1.011

[Light comparison](Light.png) · [Dark comparison](Dark.png)

The percent and per mille signs use one shared ring shape per style. Each ring has identical inner and outer geometry up to translation. The vertical hint program rounds the same diameter for each ring. The diagonal and advance widths are unchanged. The rings have more clearance from the diagonal and from each other.

Run `python lab/1.011/build.py` with fontTools at the repository root. The build uses 1.010 as its input. All five TTFs passed OTS. The saved outlines were checked for identical ring coordinates after translation.

DirectWrite tests covered 960 samples per profile and version across both signs, five styles, 16 sizes from 9 to 42 px, two backgrounds and three horizontal positions. A warning means the expected count of enclosed spaces or connected parts was missed at all three thresholds (35%, 50%, 65%). At gamma 1.8 the warning count fell from 187 to 120 for RGB ClearType 100% with contrast 0.5 and from 167 to 106 for 50% with contrast 1.0 and shifted positions. Respectively 27 and 29 warnings were new. These checks measure topology. Subpixel positioning can still affect apparent weight and shape.
