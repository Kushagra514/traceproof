from checks.capacity import replicas_zero, resource_limits
from checks.config import env_diff
from checks.network import no_endpoints
from checks.pods import crash_loop, image_pull, oom_killed, rollout_stuck
from checks.startup import cannot_create, cannot_schedule, config_error
from checks.timing import change_before_errors
from checks.traffic import policy_blocks, port_mismatch

# name -> function. Gemini may only choose names from this table.
CHECKS = {f.__name__: f for f in (
    env_diff, oom_killed, crash_loop, image_pull, rollout_stuck,
    replicas_zero, resource_limits, no_endpoints, cannot_schedule, cannot_create, config_error, port_mismatch, policy_blocks, change_before_errors)}
