from math import dist, isfinite


def program_report(moves, profile):
    limits = profile.get("limits", {})
    travel = profile.get("vm",{}).get("axes",{}).get("travel_mm")
    rows = ["Bahn im Programmkoordinatensystem (mm)"]
    points = [moves[0].start] + [m.end for m in moves]
    for i,axis in enumerate("XYZ"):
        values = [pt[i] for pt in points]
        lower, upper = min(values), max(values)
        span = f"{axis}   {lower:.3f} bis {upper:.3f}"
        bounds = limits.get(axis)
        if bounds is None:
            result = "Grenzen unbekannt"
        elif not (isinstance(bounds,list) and len(bounds)==2 and
                  all(type(v) in (float,int) and isfinite(v) for v in bounds)
                  and bounds[0] < bounds[1]):
            result = "Ungültige Profilgrenzen"
        else:
            lo,hi = bounds
            first = next((k for k,v in enumerate(values) if not lo <= v <= hi),None)
            if first is None:
                result = "innerhalb der Profilgrenzen"
            elif first == 0:
                result = "Start außerhalb des Profils"
            else:
                result = f"außerhalb ab Zeile {moves[first-1].line}"
        rows.append(f"{span}   ·   {result}")
    if travel:
        spans = [max(coords)-min(coords) for coords in zip(*points)]
        rows.append("XP-Profil · Verfahrwege XYZ (ungeprüft)   " +
                    " × ".join(map(str,travel))+" mm")
        for axis,span,available in zip("XYZ",spans,travel):
            if span > available + 1e-8:
                rows.append(f"Hinweis {axis} · Bahnspanne um {span-available:.3f} mm größer als Profilweg")
    rows.append("")
    for rapid,name in [(True,"Eilgang"),(False,"Vorschubweg")]:
        length = sum(dist(m.start,m.end) for m in moves if m.rapid == rapid)
        rows.append(f"{name}   {length:.2f} mm")
    rows.append(f"Verweilzeit   {sum(m.seconds for m in moves if m.dwell):.2f} s")
    rows.append(f"Simulationszeit   {sum(m.seconds for m in moves):.2f} s")
    rows.append("Werkzeuge   " + (", ".join(f"T{n:02}" for n in sorted(
        {m.tool for m in moves if m.tool is not None})) or "keine Angabe"))
    rows.extend(["", "Bahnwerte aus der Simulation. Werkzeug, Halter und reale Aufspannung gesondert prüfen.",
                 "Keine Prüfung der realen Maschine oder ihrer Nullpunkte."])
    return "\n".join(rows)

def machine_info(profile):
    vm = profile["vm"]
    axes,ref,sp = vm["axes"],vm["reference"],vm["spindle"]
    hw,usb = profile["hardware"],profile["usb_test"]
    steps = 360/axes["full_step_deg"]*(2 if axes["half_step"] else 1)/axes["pitch_mm_rev"]
    def xyz(values):
        return " / ".join(map(str,values))
    return "\n".join([
        f'{profile["machine"]["name"]}   ·   Baujahr {profile["machine"]["year"]}',
        f'{hw["connection"]}   ·   Typenschild {hw["serial"]}',
        "",
        f'USB-Test am {usb["date"]:%d.%m.%Y}   ·   SF-C2 getrennt',
        f'{usb["vendor_id"]}:{usb["product_id"]}   ·   Treiber {usb["driver_version"]}   ·   Firmware {usb["firmware"]}   ·   Board {usb["board"]}',
        f'Status   {usb["status"]}',
        "",
        f'{vm["software"]}   ·   {vm["profile"]}',
        "XP-Profilwerte · an der Maschine ungeprüft",
        f'Verfahrwege XYZ   {xyz(axes["travel_mm"])} mm',
        f'Maximum XYZ   {xyz(axes["max_mm_min"])} mm/min',
        f'Positionieren / Z heben / senken   {vm["positioning_mm_min"]} / {vm["z_lift_mm_min"]} / {vm["z_lower_mm_min"]} mm/min',
        f'{axes["pitch_mm_rev"]:g} mm/U   ·   {axes["full_step_deg"]}°   ·   rechnerisch {steps:.3f} Schritte/mm',
        f'Z-Nullpunkt   {vm["z_zero"]}',
        f'Referenz   {xyz(ref["positions"])}   ·   Reihenfolge {ref["order"]}',
        f'Referenzfahrt XYZ   {xyz(ref["speed_mm_min"])} mm/min',
        f'{sp["profile"]}   ·   {sp["min_rpm"]}–{sp["max_rpm"]} U/min   ·   Einbau ungeprüft',
        "",
        f'Offen: Referenzabstand XYZ {xyz([f"{v:.3f}" for v in ref["distance_mm"]])} mm',
        f'Frühere Firmware-Standardanzeige   {ref["earlier_firmware_default_mm"]:.3f} mm',
        "Keine Übernahme als aktive Grenzwerte oder Nullpunkte.",
    ])
