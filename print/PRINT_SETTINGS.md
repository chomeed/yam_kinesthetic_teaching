# YAM Ultra teaching handle v6 + U2D2/Power Hub case: print settings and hardware

Version: handle v6, bracket revision d (2026-12-30); case lid added 2027-01-01.

Files are already in print orientation (flat face on the bed). Do not rotate or auto-orient them.

## What to print (two arms)

| File | Qty | Size on bed (mm) | Height | Infill | Walls | Notes |
|---|---|---|---|---|---|---|
| 1_bracket.stl | 2 | 111 x 47 | 70 | 50% gyroid | 4 | 5 mm brim (tall, small footprint). Print ONE first and test-fit on the gripper. |
| 2_grip_main.stl | 2 | 51 x 107 | 32 | 35-40% gyroid | 4 | 29 x 34 mm bridge over the servo pocket |
| 3_grip_cover.stl | 2 | 50 x 107 | 16 | 35-40% gyroid | 4 | |
| 4_trigger_lever.stl | 2 | 43 x 35 | 17 | 100% | 4 | small part, print solid |
| 5_u2d2_phb_case.stl | 1 | 82 x 63 | 12 | 20% | 3 | one case serves both handles; PLA is fine |
| 6_u2d2_phb_lid.stl | 1 | 54 x 63 | 28 | 20% | 3 | optional lid for the case; prints roof down; PLA is fine |

## Settings for all parts

| Setting | Value |
|---|---|
| Material | PETG for the handle parts (the bracket sits on the warm gripper motor); PLA only for a fit test or the case |
| Nozzle / layer height | 0.4 mm / 0.2 mm |
| First layer | 0.2 mm, elephant-foot compensation about 0.15 mm (the mating faces print on the bed) |
| Top / bottom | 5 layers each (1.0 mm) |
| Supports | none |
| Brim | bracket only: outer brim, 5 mm |
| Seam | rear / aligned |
| Temperatures, speeds, cooling | your filament's own PETG preset; keep part cooling on for the bridges |

In Bambu Studio and OrcaSlicer the per-part settings are called Wall loops, Sparse infill density and Sparse infill pattern.

One set of parts 1-4 fits a 220 x 220 mm bed. Filament: about 150 g per handle (300 g for two) plus about 15 g for the case and about 20 g for its lid.

## Hardware

Screws are M3 socket-head cap screws (head pockets are 6.2 mm wide, 3.3 mm deep; button heads also fit). Nuts are standard M3 hex nuts (5.5 mm across flats).

| Where | Per handle | For two handles |
|---|---|---|
| Bracket -> gripper back face | 2 x M3x10 (M3x8 if the holes are shallower than 6.5 mm) | 4 |
| Bracket ears -> gripper sides | 4 x M3x8 | 8 |
| Grip -> bracket | 4 x M3x16 + 4 nuts | 8 + 8 nuts |
| Grip halves together | 1 x M3x30 + 4 x M3x25 + 5 nuts | 2 + 8 + 10 nuts |
| Trigger lever -> servo horn | 4 x M2x6 pan-head tapping screws: the short ones in the XL330 box (never the M2x8 ones: they hit the servo case) | 8 |
| Trigger | 1 x XL330-M077-T | 2 |

Case (once):
- 4 x M3x8 (or M3x6): Power Hub board onto the four posts; the screws cut their own thread in the 2.7 mm holes.
- U2D2 onto the Power Hub board with the plastic rivets from the Power Hub set.
- 2 x M4 screws (length to suit your base) through the ears, and 2 small cable ties (2 mm wide) for cable strain relief.

Lid for the case (optional):
- 3 x M3x25. They go through the lid and the board into three of the case's posts, in place of the M3x8 there. Only M3x25 fits: the screw head sits 17.5 mm above the board, which leaves 5.9 mm of thread in the post.
- The corner beside the power switch has no lid over it, so the switch, the power light and the MOLEX connector stay reachable. That corner keeps its M3x8.
- The lid expects the U2D2 to lie flat on the far end of the Power Hub board with its USB port on the switch side, as ROBOTIS mounts it.

Fitting the lid:
1. Plug in and route everything first: USB into the U2D2, the short cable from the U2D2 to the hub, one cable to each handle, power. The screw terminal cannot be reached once the lid is on.
2. Take out three of the four M3x8: all except the one beside the power switch.
3. Lower the lid over the boards. The USB plug goes into the slot on the switch side, the handle cables into the slot on the opposite side, the power plug into the front opening. No wire may sit under a column or under the lid's rim.
4. Put the 3 x M3x25 into the three holes in the roof. Stop when they are snug: they cut their thread in plastic.

Shopping total: M3x8 x 12, M3x10 x 4, M3x16 x 8, M3x25 x 11 (8 without the case lid), M3x30 x 2, M3 hex nuts x 18, M2x6 tapping x 8, M4 x 2, cable ties x 2. Buy spares.
Tools: 2.5 mm hex key, small Phillips driver, 3 mm hex key or driver for the M4.

## Motor cable

The bracket's tongue has a cut-out for the gripper motor's power/CAN plug and its retaining strap, which hang under the motor housing at the rear. The motor's cable leaves the plug toward the gripper, right above the cut-out. Either let it drop into the cut-out and run back under the plug to the wrist, or lead it sideways over one of the two prongs. Check that the cable loop stays free when the wrist rolls through its full range.

## Not verified
- The revision d bracket has not been test-fitted on a gripper yet.
- The gripper's screw-hole positions (2 on the back face, 4 on the sides) are assumed from I2RT's models. That is why the first bracket is a fit test.
- The cut-out's size comes from the fit-test photos: plug and strap heights and positions are measured (about +-0.5 mm), but their WIDTH is not visible in any photo and is assumed (plug about 14 mm, strap loop about 19 mm, centred). The cut-out is 24 mm wide: if the strap loop around your motor's plug is wider than about 22 mm, the bracket will not seat.
- The Power Hub board's hole positions are scaled from ROBOTIS's photo (about +-0.5 mm).
- The case lid has not been test-fitted. Its openings are placed from ROBOTIS's photos and drawings: the hub board's parts to about +-0.5 mm, the U2D2's position on the board to about +-1 mm. It assumes the U2D2's top is 14.9 mm above the board and that a plug on top of the U2D2 with its wire loop needs no more than 11 mm.
