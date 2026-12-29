"""Print settings that Bambu Studio has but none of its process presets mentions.

The presets only list what they change from Bambu Studio's defaults, so their keys alone
would leave out settings such as ``brim_type``. Names from Bambu Studio 02.07.01.62. One that
a later version adds is accepted as soon as a process preset uses it.
"""

from typing import Final

_NAMES = """
    accel_to_decel_enable accel_to_decel_factor alternate_extra_wall apply_scarf_seam_on_circles
    bridge_angle brim_type default_jerk detect_narrow_internal_solid_infill
    embedding_wall_into_infill enable_mixed_color_sublayer
    enable_order_independent_overlap_carving enforce_support_layers
    ensure_vertical_shell_thickness exclude_object filter_out_gap_fill flush_into_infill
    flush_into_objects flush_into_support gcode_add_line_number independent_support_layer_height
    infill_jerk initial_layer_flow_ratio initial_layer_jerk inner_wall_jerk interlocking_beam
    interlocking_beam_layer_count interlocking_beam_width interlocking_boundary_avoidance
    interlocking_depth interlocking_orientation internal_solid_infill_pattern ironing_direction
    ironing_pattern is_infill_first max_volumetric_extrusion_rate_slope_negative
    max_volumetric_extrusion_rate_slope_positive min_bead_width min_feature_size
    mmu_segmented_region_interlocking_depth mmu_segmented_region_max_width
    only_one_wall_first_layer ooze_prevention outer_wall_jerk precise_outer_wall
    precise_z_height prime_tower_extra_rib_length prime_tower_fillet_wall prime_tower_infill_gap
    prime_tower_rib_wall prime_tower_rib_width prime_tower_skip_points print_flow_ratio
    process_notes raft_contact_distance raft_expansion raft_first_layer_density
    raft_first_layer_expansion role_base_wipe_speed seam_gap seam_slope_conditional
    seam_slope_entire_loop seam_slope_inner_walls seam_slope_steps slice_closing_radius
    slicing_mode smooth_speed_discontinuity_area sparse_infill_anchor sparse_infill_anchor_max
    spiral_mode_max_xy_smoothing spiral_mode_smooth support_angle
    support_bottom_interface_spacing support_critical_regions_only
    support_interface_not_for_body support_object_first_layer_gap support_remove_small_overhang
    thick_bridges timelapse_type top_area_threshold top_one_wall_type top_surface_jerk
    top_z_overrides_xy_distance travel_jerk tree_support_branch_diameter_angle
    tree_support_branch_distance wall_distribution_count wall_sequence wall_transition_angle
    wall_transition_filter_deviation wall_transition_length wipe_speed
"""

NOT_IN_PRESETS: Final = frozenset(_NAMES.split())
