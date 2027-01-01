# yam_kinesthetic_teaching

A 3D-printed teaching handle for the I2RT YAM Ultra arm with the linear 4310 gripper. It bolts onto the gripper so you can guide the arm by hand. Its trigger turns a DYNAMIXEL XL330-M077-T, which is read to command the gripper opening.

Version: handle v6, bracket revision d (2026-12-30); case lid added 2027-01-01.

## What is here

| Folder | Contents |
|---|---|
| `print/` | Six STL files, already in print orientation (mm): the handle's four parts, plus a case and an optional lid for the U2D2 and its Power Hub board. `PRINT_SETTINGS.md` has the slicer settings, quantities and screws |
| `urdf/` | `yam_ultra_handle.urdf` and its meshes (metres), for simulation |
| `software/` | Runs the trigger: calibrate it, hold it open like a spring, and read it as 0 (open) to 1 (closed) |

## Printing

Follow [print/PRINT_SETTINGS.md](print/PRINT_SETTINGS.md). Print one bracket first and test-fit it on the gripper before printing the rest.

## Trigger

With the servo on a U2D2 and its own 5 V supply:

    cd software
    ./gripper setup    # set the open and closed poses, once
    ./gripper hold     # springs back open; prints 0 to 1

See [software/README.md](software/README.md) for the full guide.

## Simulation

[urdf/yam_ultra_handle.urdf](urdf/yam_ultra_handle.urdf) models the assembled handle as one rigid link, `teaching_handle`, fixed to a link named `gripper`. That is the `gripper` link of I2RT's YAM URDFs, with the same frame, so the handle needs no offset.

To put the handle on a robot:

1. Copy the `teaching_handle_mount` joint and the `teaching_handle` link from the file into your robot's URDF.
2. Copy `urdf/meshes/` next to that URDF.

What the model contains:

- **Visual:** the four printed parts in their assembled positions.
- **Collision:** the grip halves and the trigger as meshes (simulators use their convex hulls), the bracket as six boxes.
- **Mass:** 0.20 kg, estimated from the print settings (PETG) plus the servo and the screws.
- **Trigger:** fixed at its rest position.

The file loads in MuJoCo 3.8 (attached to I2RT's `yam_ultra` v2 URDF) and in Newton. Its collision shapes stay at least 2.5 mm clear of the fingers over the whole jaw stroke.

## Not verified

- The revision d bracket has not been test-fitted on a gripper yet.
- The mass and inertia are estimates. The handle has not been weighed.
- The case lid has not been test-fitted on the boards yet.
