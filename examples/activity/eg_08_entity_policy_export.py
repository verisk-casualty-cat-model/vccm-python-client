from pathlib import Path

from api_call.client import APIClient
from auth.okta_auth import Auth


def main():
    # TODO - provide authorization settings - see README.md for details
    auth_settings = {}

    auth = Auth(tenant="test", role="basic", settings=auth_settings)
    client = APIClient(auth=auth)

    # TODO - provide id of the finished (simulated) source activity
    source_activity_id = "<your_source_activity_id>"
    output_dir = Path("entity_policy_output")

    # Entity-Policy export: one row per portfolio row (entity x policy layer) with the portfolio's columns.
    #   stochastic source activity    -> exportType 'yelt'
    #   deterministic source activity -> exportType 'aal' (loss by accident year adds AccidentYear)
    export = client.activity().export_entity_policy(source_activity_id, wait=True, name="entity-policy-export")
    print(f"Export activity {export.activityId} finished with status {export.status.value}")

    output_dir.mkdir(exist_ok=True)
    report = client.activity().report(export.activityId)
    if report is None:
        print("No report found for this activity.")
        exit(1)

    for filename, content in report.files():
        if "entity_policy" not in filename or not filename.endswith(".csv"):
            continue
        target = output_dir / Path(filename).name
        target.write_bytes(content.getvalue())
        print(f"Saved {target}")


if __name__ == "__main__":
    main()
