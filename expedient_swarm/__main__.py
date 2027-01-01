"""Default local swarm planner, with fictional opaque references only."""
import json
from dataclasses import asdict
from . import plan,digest
def main():
    print(json.dumps({"mode":"preparation_swarm","provider_state":"unmounted","external_submission":False,
                      "tasks":[asdict(w) for w in plan(digest(["fictional_job"]),digest(["fictional_profile"]))]},indent=2))
if __name__=="__main__":main()
