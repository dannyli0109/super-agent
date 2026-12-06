// CardCam Zero - part dispatcher.
// Preview: openscad cardcam_case.scad
// Export : openscad -D 'which="front"' -o front.stl cardcam_case.scad
include <parts.scad>

which = "assembly";   // overridden with -D

if (which == "assembly")       assembly();
else if (which == "exploded")  exploded();
else if (which == "front")     front_body();
else if (which == "lens_housing") lens_housing();
else if (which == "lens_ring") lens_ring();
else if (which == "rear_bezel") rear_bezel();
else if (which == "hood")      screen_hood();
else if (which == "key_panel") key_panel();
else if (which == "key_caps") key_caps_assembly();
else if (which == "shutter_cap") shutter_cap();
else if (which == "fit_gauge") fit_gauge();
else if (which == "front_print") print_front_body();
else if (which == "rear_print") print_rear_bezel();
else if (which == "lens_housing_print") print_lens_housing();
else if (which == "lens_ring_print") print_lens_ring();
else if (which == "hood_print") print_hood();
else if (which == "key_panel_print") print_key_panel();
else if (which == "key_caps_print") print_key_caps();
else if (which == "shutter_cap_print") print_shutter_cap();
else if (which == "gauge_print") print_fit_gauge();
else echo(str("Unknown part: ", which));
