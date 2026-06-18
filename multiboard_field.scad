// Reference Multiboard 2x5 field for the XR18 cartridge.

include <vendor/multiboard/BoardModule_module.scad>

multiboard_grid = 25;
multiboard_cols = 2;
multiboard_rows = 5;

translate([
    -((multiboard_cols + 1) * multiboard_grid) / 2,
    -((multiboard_rows + 1) * multiboard_grid) / 2,
    0,
])
    MultiboardSection(
        start = [1, 1],
        end = [multiboard_cols, multiboard_rows],
        PegsPosX = false,
        PegsNegX = false,
        PegsPosY = false,
        PegsNegY = false,
        PegsNegXNegY = false,
        PegsPosXNegY = false,
        PegsNegXPosY = false,
        PegsPosXPosY = false
    );
