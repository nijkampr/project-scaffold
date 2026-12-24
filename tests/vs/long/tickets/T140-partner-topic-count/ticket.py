KIND = "build"
TITLE = "Partner notices counted per topic"
TEXT = """
We want to see on the dashboard what the partner sends us, per topic. Give the worker's `consumer.handle` an optional
`counters` (a `metrics.Counters`): every partner notice it handles adds 1 to `partner.<topic>`, so a notice with the
topic `fees` counts as `partner.fees`. A notice that is a repeat of one handled before does not count. Without
`counters` everything stays as it is.
"""
CHANGELOG = {"settlement-worker": "consumer: partner notices are counted per topic when counters are given"}
