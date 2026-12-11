import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from build_ecosystem_index import derive_kind

# hybrid: studies + own non-infra engine artifacts
assert derive_kind({"studies":1,"processes":2,"steps":0,"composites":1,"investigations":0}) == "hybrid"
# workspace: studies, no engine artifacts
assert derive_kind({"studies":2,"processes":0,"steps":0,"composites":0,"investigations":1}) == "workspace"
# simulator: engine artifacts, no studies
assert derive_kind({"studies":0,"processes":3,"steps":1,"composites":0,"investigations":0}) == "simulator"
# other: nothing
assert derive_kind({"studies":0,"processes":0,"steps":0,"composites":0,"investigations":0}) == "other"
# infra-only steps do NOT make a studies-bearing repo hybrid (reuses _INFRA_EDGE_KINDS)
assert derive_kind({"studies":1,"processes":0,"steps":1,"composites":0,"investigations":0},
                   steps=[{"name":"E","kind":"emitter"}]) == "workspace"
print("ok")
