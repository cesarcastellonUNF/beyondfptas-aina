# Metric definitions and statistical unit

| Quantity | Definition and interpretation |
| --- | --- |
| Reward | Negative confidentiality loss, availability loss and defensive action cost combined |
| Privileged exposure | Post-step root/SYSTEM Red host-turns, excluding User0; unweighted, may exceed horizon |
| Compromise event | Episode-local host event beginning with a post-step Red session; reinfection creates another event |
| Detection | First ordinary wrapper flag during an event |
| Response | Completion boundary of attempted Remove/Restore on an event active before the step |
| Remediation | Successful response plus absence of Red after the action |
| Missing stage / censored event | Stage unobserved before clearance or horizon; includes competing termination, not assumed independent censoring |
| Observed delay | Stage time minus event onset, conditional on observation; not an unconditional response-time estimate |
| Actual Impact | Red Impact attempt/success, distinct from compromise exposure |
| Deployment cost | Opening action steps that displace shared reactive turns |

Main contrasts are policy minus reactive; budget contrasts are cap eight minus cap four. Within each repetition, seed-matched episode differences are averaged. The five resulting block means define a Student t interval with four degrees of freedom. Intervals are pointwise and unadjusted for multiplicity. Reset-seed matching does not enforce the same attack path after policies diverge.

The reactive baseline is duplicated across caps; those records are not independent evidence. Pooled event counts/rates are descriptive. Events are dependent and should not be treated as independent Bernoulli observations. Conditional delay means and pooled missing-stage rates describe different aspects of response.

Reward reweighting holds executed trajectories fixed; it does not train, plan or execute a different policy. The descriptive screen is exploratory and threshold-sensitive, not a security certificate. Calibration weights use separate simulator-ground-truth summaries; the within-episode reactive controller reads ordinary observations.
