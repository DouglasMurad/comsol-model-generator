# What the checks cover

## Electrostatic reference

A sphere of relative permittivity εᵣ sits in a vacuum background inside a 6 µm cube. Its centre is (x₀, 0, 0). The electric field at infinity is parallel to z. The six exterior faces use the analytical exterior potential for a sphere of radius a, with r measured from the displaced centre.

$$
V = -E_0 z \left(1-\frac{\epsilon_r-1}{\epsilon_r+2}\frac{a^3}{r^3}\right)
$$

The expected field magnitude at the centre is 3E₀/(εᵣ + 2). Python computes this value separately from the COMSOL result. The boundary condition encodes the analytical exterior solution. This is a benchmark for the generation and sampling workflow.

[Background on the dielectric sphere solution](https://courses.physics.illinois.edu/phys435/fa2014/Lectures/Lecture18.pdf)

## Live verification

A COMSOL run on Windows used the default sweep, with E₀ = 1 MV/m. Values are rounded.

| Radius (µm) | εᵣ | Expected (V/m) | COMSOL (V/m) | Absolute relative error |
| ---: | ---: | ---: | ---: | ---: |
| 0.75 | 2 | 750,000 | 750,059 | 0.00788% |
| 0.75 | 4 | 500,000 | 500,064 | 0.01288% |
| 1.00 | 2 | 750,000 | 750,029 | 0.00389% |
| 1.00 | 4 | 500,000 | 500,068 | 0.01351% |

A separate case with x₀ = −0.4 µm, radius 0.75 µm and εᵣ = 2 gave 750,066 V/m. These results cover a single point per case and one mesh setting. They do not establish convergence across the domain.

## Saved model checks

The builder writes an unsolved model to work, removes it from the session and reloads it. It checks the four parameters and sphere expressions, two domains, 14 boundaries, the material selection and absence of a solution sequence. The study and mesh instructions remain available in the saved model. The optional solve runs on the reopened copy in memory.

The example assumes sphere domain 2 and outer boundaries 1, 2, 3, 4, 5 and 14. Confirm these IDs if you change the geometry or use a different COMSOL installation. Counts alone cannot establish boundary identity.

## Reading the manifest

* **planned** means no completed model has been recorded. During a run, Python waits for the Java batch to finish before collecting outputs.
* **generated** means the reopened model passed the structural checks.
* **verified** adds a finite centre-field measurement within 1% of the prediction. The tolerance is a workflow check chosen for this example. The relative_error column stores a fraction.
* **review** means a required check failed or the run could not finish. Inspect work/batch.log and the terminal. A Java failure can leave later cases unattempted.

Accepted files move into blank. SHA-256 records their bytes for later comparison. The model paths are relative to the run directory. Do not treat the presence of an MPH file alone as proof of success.

## Requirements and recovery

The tested Windows installation provided a Java runtime and Eclipse compiler under the COMSOL installation root. The fallback uses comsolcompile.exe and may require a configured JDK. Other installations have not been validated. Use an account with a COMSOL licence and write access to the output directory.

If interrupted, inspect the work directory and rerun into a fresh path. There is no automatic resume. For use with a separate batch runner, supply the models from blank and configure the study and output naming in that runner.

[Return to README](../README.md)
