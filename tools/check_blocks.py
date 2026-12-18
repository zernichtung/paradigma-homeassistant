"""Verify that every register the platforms read is covered by a coordinator block."""
import ast, sys, pathlib

COMP = pathlib.Path(sys.argv[1]) / "custom_components" / "paradigma"


class Any:
    """Stub for Home Assistant constants: any attribute access yields a marker."""
    def __getattr__(self, name):
        return f"<{name}>"


def grab(filename, varname, extra=None):
    """Exec just the assignment of `varname` from `filename` with stubbed names."""
    src = (COMP / filename).read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == varname for t in targets):
                ns = {
                    "UnitOfTemperature": Any(), "UnitOfEnergy": Any(), "UnitOfPower": Any(),
                    "UnitOfTime": Any(), "UnitOfMass": Any(), "SensorDeviceClass": Any(),
                    "UnitOfVolumeFlowRate": Any(),
                    "CONF_SOLAR": "solar_installed", "CONF_HK2": "hk2_installed",
                    "CONF_HK3": "hk3_installed",
                    "CONF_POOL": "pool_installed", "CONF_ROOM": "room_sensor_installed",
                    "CONF_BOILER": "boiler_installed", "CONF_WOOD": "wood_installed",
                    "CONF_EMS": "ems_installed",
                    "CONF_EXPRESSO": "expresso_installed",
                }
                ns.update(extra or {})
                exec(compile(ast.Module(body=[node], type_ignores=[]), filename, "exec"), ns)
                return ns[varname]
    raise SystemExit(f"{varname} nicht in {filename} gefunden")


class RegisterBlock:
    def __init__(self, unit_id, kind, start, count, needs, requires=None):
        self.unit_id, self.kind, self.start, self.count = unit_id, kind, start, count
        self.needs, self.requires = needs, requires
    def covers(self, unit_id, kind, address):
        return (self.unit_id == unit_id and self.kind == kind
                and self.start <= address <= self.start + self.count - 1)
    def __str__(self):
        gate = f"  [nur wenn {self.requires}]" if self.requires else ""
        return (f"Unit {self.unit_id} {self.kind:<8} {self.start:>2}-"
                f"{self.start + self.count - 1:<2} ({self.count:>2} Register){gate}")


blocks = grab("coordinator.py", "BLOCKS", {"RegisterBlock": RegisterBlock})

required = []  # (unit, kind, address, source)

for d in grab("sensor.py", "SENSOR_DEFINITIONS"):
    key, _, _, _, reg_type, offset, _, unit_id = d
    if "holding_32" in reg_type:
        required += [(unit_id, "holding", offset, key), (unit_id, "holding", offset + 1, key)]
    elif "input" in reg_type:
        required.append((unit_id, "input", offset, key))
    else:
        required.append((unit_id, "holding", offset, key))

for key, address in grab("binary_sensor.py", "BINARY_SENSORS"):
    required.append((1, "coil", address, key))

print("Bloecke:")
for b in blocks:
    print("  " + str(b))

missing = [r for r in required if not any(b.covers(r[0], r[1], r[2]) for b in blocks)]
print(f"\n{len(set((u, k, a) for u, k, a, _ in required))} benoetigte Adressen, "
      f"{len(blocks)} Requests pro Zyklus (max., bei allen Komponenten aktiv)")

if missing:
    print("\nFEHLT:")
    for unit, kind, address, src in missing:
        print(f"  Unit {unit} {kind} {address}  <- {src}")
    sys.exit(1)
print("\nAlle benoetigten Register sind durch Bloecke abgedeckt.")

# Registers read but not used by any entity (harmless, just FYI)
req_set = {(u, k, a) for u, k, a, _ in required}
extra = [(b.unit_id, b.kind, a) for b in blocks
         for a in range(b.start, b.start + b.count) if (b.unit_id, b.kind, a) not in req_set]
if extra:
    print("Mitgelesen, aber von keiner Entity genutzt: "
          + ", ".join(f"u{u}/{k}/{a}" for u, k, a in extra))
