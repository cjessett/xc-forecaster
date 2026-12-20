# Forecast release criteria v1

Before any final as-issued holdout, require at least 100 scored independent days spanning two seasons, 80% coverage of supplied days, strictly better loss than the training baseline and documented as-issued inputs. Include missing days. Use one daily target per model, horizon, route and metric. A flight-level replay needs a prespecified pilot selection rule before using this day-level gate.

For distances require 75–85% central interval coverage and compare average three-level pinball loss. For probability require 20 events and 20 non-events and weighted absolute calibration error at most 0.05 across tenths. Report Brier loss. Failed gates suppress the affected metric only. Physical onset requires independent identification as well.

No issued flight-outcome series currently qualifies. The one R3 wind comparison is insufficient. Do not promote retrospective analysis or synthetic gate tests.
