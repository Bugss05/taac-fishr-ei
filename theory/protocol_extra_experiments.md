# Protocol of the two extra experiments

Written on 9 December 2026, **before running them**. Everything else in the project was already finished, and these two questions came from its results.

## Experiment 1: can Fishr-EI be repaired?

Waterbirds, label noise 0, 0.05, 0.10 and 0.25, seeds 0 to 9. Same features, trainer, grid (lambda in 1e2..1e6, l2 in 1e-3..1e-1) and selection as the noise study: best mean worst-group accuracy on the clean validation set. The test set is only read to report.

Two repairs, taken from what GraSP does:

* **class**: run the Fishr-EI criterion separately inside each class; the two small groups form group 1, the two large groups form group 0.
* **filter**: remove the fraction rho of the training examples with the largest loss under the frozen reference ERM, refit the reference on the rest, infer the split and train Fishr without the removed examples. rho in {0, 0.05, 0.10, 0.25} is chosen on validation together with lambda and l2. rho = 0 is the original method.
* **filter + class**: both.

To be fair, the rivals (EIIL, ERM errors, random, plain ERM) get the same filter, with their own rho chosen in the same way.

**Primary tests:** each repair against the original Fishr-EI at each noise level (3 x 4 = 12 paired two-sided Wilcoxon tests, Holm).

**A repair counts as working if** it is significantly above Fishr-EI at noise 0.05 **and** 0.10, and not significantly below it at noise 0.

**Secondary (exploratory):** each repair against the rivals with the same filter.

## Experiment 2: does the collapse on Colored MNIST come from the penalty?

Colored MNIST, label noise 0.05 and 0.25, seeds 0 to 9, same data, reference models and code as the failure diagnostic. Splits: Fishr-EI, EIIL, ERM errors, ideal colour split and true environments. lambda in {0, 1e2, 1e3, 1e4}, plus the paper's 91257 where no saved run exists. Nothing is selected: the whole curve is reported.

**If the penalty causes the collapse,** Fishr-EI's training accuracy should go back above 60% in at least 8 of 10 seeds at some smaller lambda.

**If a smaller lambda rescues the method,** Fishr-EI's test accuracy should also be above plain ERM (77.0% at noise 0.05, 15.2% at 0.25) *and* above 60%, at the same lambda.

The best lambda on this curve would be chosen by looking at the test set, so it is never reported as the method's accuracy.
