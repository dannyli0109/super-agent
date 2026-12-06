include <parts.scad>
rotate([0,0,180]) {
    color([0.10,0.10,0.11]) rear_bezel();
    color([0.08,0.08,0.09]) screen_hood();
    device_proxy();
}
