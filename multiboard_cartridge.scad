// XR18 case Multiboard cartridge.
//
// The Multiboard field is generated from the downloaded OpenSCAD generator and
// official remixing components in vendor/multiboard/. This wrapper adds only
// the XR18 case-specific rear slide slots and top snap latch.

include <vendor/multiboard/BoardModule_module.scad>

cartridge_w = 56;
cartridge_h = 140;
cartridge_t = 6.4;

multiboard_grid = 25;
multiboard_cols = 2;
multiboard_rows = 5;

rail_edge_inset = 4;
rail_stem_w = 3;
rail_cap_w = 7;
rail_stem_d = 5;
rail_cap_d = 2;
panel_clearance = 0.35;

latch_tab_w = 14;
latch_tab_h = 18;
latch_tab_t = 1.4;
latch_hook_h = 0.8;

module xr18_rail_slots() {
    for (x_dir = [-1, 1]) {
        x_c = x_dir * (cartridge_w / 2 - rail_edge_inset);
        translate([x_c, 0, rail_stem_d / 2])
            cube(
                [
                    rail_stem_w + 2 * panel_clearance,
                    cartridge_h + 2,
                    rail_stem_d + panel_clearance,
                ],
                center = true
            );
        translate([x_c, 0, rail_stem_d + rail_cap_d / 2])
            cube(
                [
                    rail_cap_w + 2 * panel_clearance,
                    cartridge_h + 2,
                    rail_cap_d + panel_clearance,
                ],
                center = true
            );
    }
}

module xr18_snap_latch() {
    translate([0, cartridge_h / 2 + latch_tab_h / 2, latch_tab_t / 2])
        cube([latch_tab_w, latch_tab_h, latch_tab_t], center = true);
    translate([0, cartridge_h / 2 + latch_hook_h / 2, cartridge_t + latch_hook_h / 2])
        cube([latch_tab_w, latch_hook_h, latch_hook_h], center = true);
}

module xr18_latch_lead_in_cut() {
    translate([0, cartridge_h / 2 + latch_hook_h / 2, cartridge_t + latch_hook_h])
        rotate([45, 0, 0])
            cube([latch_tab_w + 2, latch_hook_h * 3, latch_hook_h], center = true);
}

module xr18_multiboard_field() {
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
}

module xr18_multiboard_cartridge() {
    difference() {
        union() {
            xr18_multiboard_field();
            xr18_snap_latch();
        }
        xr18_rail_slots();
        xr18_latch_lead_in_cut();
    }
}

xr18_multiboard_cartridge();
