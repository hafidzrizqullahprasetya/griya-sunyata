"""Check the level for holes the player could fall or walk through. Run inside the Unreal editor (PIE stopped):

    import runpy; runpy.run_path(".../Scripts/audit_collision.py", run_name="__main__")

Three checks, all with the same visibility traces and capsule sweeps the game uses:
  1. floor: a grid of downward traces over every walkable area must land on a surface near floor height;
  2. walls: capsule sweeps from the middle of each area outward must stop inside the area, never beyond its walls;
  3. windows: a sweep through each window opening must be stopped by the window.
Prints one line per problem and a summary. No problems = "AUDIT OK".
"""
import math

import unreal

ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
SL = unreal.SystemLibrary
VIS = unreal.TraceTypeQuery.ECC_VISIBILITY
RADIUS, HALF = 34.0, 88.0        # the player capsule

# name: (x0, y0, x1, y1, floor z) of the space the player may stand in, and how far a sweep may travel at most
AREAS = {
    "Kamar Tidur": (0, 0, 500, 600, 0.0),
    "Ruang Kerja": (520, 0, 1220, 600, 0.0),
    "Lorong Gerbang": (780, 640, 980, 1620, 0.0),
    "Pekarangan": (402, 1682, 1358, 2518, -4.0),
}
# doorways (and the fence gap) join areas, so a sweep may leave through them: (x0, y0, x1, y1)
OPENINGS = ((495, 245, 525, 365), (815, 595, 945, 645), (795, 1615, 965, 1690), (785, 2510, 975, 2570))
WINDOWS = {"jendela kamar": ((120, 480, 165), (-120, 480, 165)), "jendela ruang kerja": ((880, 120, 165), (880, -120, 165))}


def _hit(result):
    if result is None:
        return None
    t = result.to_tuple()
    return {"blocking": t[0], "distance": t[3], "location": t[4], "actor": t[9]}


def trace(a, b):
    world = ues.get_editor_world()
    return _hit(SL.line_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), VIS, False, [], unreal.DrawDebugTrace.NONE, True))


def sweep(a, b):
    world = ues.get_editor_world()
    return _hit(SL.capsule_trace_single(world, unreal.Vector(*a), unreal.Vector(*b), RADIUS, HALF, VIS, False, [], unreal.DrawDebugTrace.NONE, True))


def label(hit):
    return hit["actor"].get_actor_label() if hit and hit["actor"] else "nothing"


def check_floor(problems):
    count = 0
    for name, (x0, y0, x1, y1, floor) in AREAS.items():
        x = x0 + 15.0
        while x < x1 - 10.0:
            y = y0 + 15.0
            while y < y1 - 10.0:
                count += 1
                hit = trace((x, y, floor + 250.0), (x, y, floor - 300.0))
                if not hit or not hit["blocking"]:
                    problems.append(f"FLOOR {name}: nothing under ({x:.0f}, {y:.0f})")
                elif hit["location"].z < floor - 6.0:
                    problems.append(f"FLOOR {name}: surface at z {hit['location'].z:.1f} under ({x:.0f}, {y:.0f}), on {label(hit)}")
                y += 35.0
            x += 35.0
    return count


def _in_opening(x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in OPENINGS)


def check_walls(problems):
    count = 0
    for name, (x0, y0, x1, y1, floor) in AREAS.items():
        z = floor + HALF + 6.0
        starts = [((x0 + x1) / 2, (y0 + y1) / 2), (x0 + 60, y0 + 60), (x1 - 60, y0 + 60), (x0 + 60, y1 - 60), (x1 - 60, y1 - 60)]
        for sx, sy in starts:
            for step in range(72):
                count += 1
                ang = math.radians(step * 5.0)
                ex, ey = sx + math.cos(ang) * 4000.0, sy + math.sin(ang) * 4000.0
                hit = sweep((sx, sy, z), (ex, ey, z))
                px, py = (hit["location"].x, hit["location"].y) if hit and hit["blocking"] else (ex, ey)
                if x0 - 2 <= px <= x1 + 2 and y0 - 2 <= py <= y1 + 2:
                    continue
                # outside the area: fine only if the straight line left through a doorway
                t_exit = _exit_point(sx, sy, ex, ey, x0, y0, x1, y1)
                if t_exit and _in_opening(*t_exit):
                    continue
                problems.append(f"WALL {name}: from ({sx:.0f}, {sy:.0f}) heading {step * 5} deg the capsule reaches ({px:.0f}, {py:.0f}), stopped by {label(hit)}")
    return count


def _exit_point(sx, sy, ex, ey, x0, y0, x1, y1):
    """Where the segment first leaves the rectangle."""
    best = None
    dx, dy = ex - sx, ey - sy
    for t in ((x0 - sx) / dx if dx else None, (x1 - sx) / dx if dx else None, (y0 - sy) / dy if dy else None, (y1 - sy) / dy if dy else None):
        if t is not None and 0.0 < t <= 1.0:
            px, py = sx + dx * t, sy + dy * t
            if x0 - 1 <= px <= x1 + 1 and y0 - 1 <= py <= y1 + 1 and (best is None or t < best[0]):
                best = (t, px, py)
    return (best[1], best[2]) if best else None


def check_windows(problems):
    for name, (inside, outside) in WINDOWS.items():
        hit = trace(inside, outside)
        if not hit or not hit["blocking"]:
            problems.append(f"WINDOW {name}: a trace passes straight through")
        else:
            print(f"window {name}: stopped by {label(hit)} after {hit['distance']:.0f} cm")
    return len(WINDOWS)


def main():
    problems = []
    floors = check_floor(problems)
    walls = check_walls(problems)
    windows = check_windows(problems)
    for line in problems[:40]:
        print(line)
    if len(problems) > 40:
        print(f"... and {len(problems) - 40} more")
    print(f"{floors} floor points, {walls} wall sweeps, {windows} windows checked: " + ("AUDIT OK" if not problems else f"{len(problems)} PROBLEMS"))
    return problems


if __name__ == "__main__":
    main()
