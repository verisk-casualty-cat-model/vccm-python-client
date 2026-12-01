import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../src')))

from api_call.arium.api.client_activity import ActivityClient, entity_policy_output
from api_call.arium.model.activity import (
    Activity, ActivityMode, ActivityStatus, OutputExportType, OutputProjection,
)


def _source(mode):
    return Activity(activityId="src-1", workspace="w", name="n", mode=mode)


class TestEntityPolicyOutput(unittest.TestCase):
    def test_stochastic_uses_yelt(self):
        item = entity_policy_output(ActivityMode.STOCHASTIC)
        self.assertEqual(item.exportType, OutputExportType.YELT)
        self.assertEqual(item.parameters.projections, [OutputProjection.ENTITY_POLICY])
        self.assertIsNone(item.parameters.perspectives)

    def test_deterministic_uses_aal(self):
        item = entity_policy_output("deterministic")
        self.assertEqual(item.exportType, OutputExportType.AAL)

    def test_unsupported_modes(self):
        for mode in ("bogus", ActivityMode.BULK_IMPORT):
            with self.assertRaises(ValueError):
                entity_policy_output(mode)


class TestExportEntityPolicy(unittest.TestCase):
    def _run(self, mode, **kwargs):
        client = MagicMock()
        ac = ActivityClient(client)
        new = MagicMock(status=ActivityStatus.COMPLETED)
        ac.get = MagicMock(side_effect=[_source(mode), new])
        with patch("api_call.arium.api.client_activity.get_content",
                   return_value={"data": {"activityId": "new-1"}}):
            result = ac.export_entity_policy("src-1", **kwargs)
        return client, result, new

    def test_stochastic_request_body(self):
        client, result, new = self._run(ActivityMode.STOCHASTIC, name="x")
        kw = client.post_request.call_args.kwargs
        self.assertEqual(kw["endpoint"], "/{tenant}/activity")
        body = kw["json"]
        self.assertEqual(body["activityType"], "lossExport")
        self.assertEqual(body["mode"], "stochastic")
        self.assertEqual(body["name"], "x")
        self.assertEqual(body["payload"]["references"], ["src-1"])
        output = body["payload"]["output"]
        self.assertEqual(len(output), 1)
        self.assertEqual(output[0]["exportType"], "yelt")
        self.assertEqual(output[0]["parameters"]["projections"], ["entity_policy"])
        self.assertIs(result, new)

    def test_deterministic_request_body(self):
        client, _, _ = self._run(ActivityMode.DETERMINISTIC)
        body = client.post_request.call_args.kwargs["json"]
        self.assertEqual(body["mode"], "deterministic")
        self.assertEqual(body["payload"]["output"][0]["exportType"], "aal")
        self.assertNotIn("name", body)

    def test_unsupported_source_mode_does_not_submit(self):
        client = MagicMock()
        ac = ActivityClient(client)
        ac.get = MagicMock(return_value=_source(ActivityMode.BULK_IMPORT))
        with self.assertRaises(ValueError):
            ac.export_entity_policy("src-1")
        client.post_request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
