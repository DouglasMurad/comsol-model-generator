# COMSOL Model Generator

Generate a set of unsolved COMSOL models from a JSON parameter sweep. Preview the cases without COMSOL, then build each model and reopen it to check the saved settings. An optional verification run compares the electric field at the sphere centre with the analytical prediction.

![COMSOL field maps for two sphere radii and two relative permittivities. The field is weaker inside each sphere and stronger near its poles.](docs/sweep.png)

The four default models were solved separately in COMSOL for this figure. Colour shows the electric-field magnitude relative to the applied field on the central XZ plane. The curves trace electric field lines. All four panels share the same scale.

Reading across each row, increasing relative permittivity from 2 to 4 reduces the predicted centre field from 750 to 500 kV/m. Reading down each column, increasing the radius changes the extent of the disturbed field while the predicted centre value stays the same.

## Preview without COMSOL

Run from the repository root with Python 3.11 or later. The Python commands use only the standard library.

~~~sh
python generate.py plan --out preview
~~~

Open **preview/manifest.csv**. Each row contains a case number, parameters, expected centre field in V/m and the relative path of the planned model. Planning creates no MPH files. Every command requires a fresh output directory.

## Generate models on Windows

Use a trusted local COMSOL installation with access to Electrostatics. The batch workflow was tested with COMSOL on 64-bit Windows. Replace the example path with your installation's win64 folder.

~~~powershell
$bin = 'C:\path\to\Multiphysics\bin\win64'
python generate.py build --bin "$bin" --out generated
~~~

The four models are in **generated/blank**. For a separate run that also solves each case in memory, use

~~~powershell
python generate.py verify --bin "$bin" --out checked
~~~

Both modes keep the saved models unsolved. Verification writes measurements and errors to **checked/manifest.csv**. To keep solved results, run a separate study on the generated inputs.

## Change the sweep

Copy [sweep.json](sweep.json) outside the repository and edit its arrays. Each combination creates one independent model. Use opposite values of centre_x_um for a mirrored pair. All four keys are required.

| Key | Meaning | Accepted range |
| --- | --- | --- |
| radius_um | Sphere radius in µm | 0.5 to 1.5 |
| relative_permittivity | Sphere relative permittivity | 1 to 20 |
| centre_x_um | Signed displacement in µm | −1 to 1 |
| field_MV_m | Applied field along z in MV/m | 0.01 to 10 |

These are bounds for this example geometry. The planner rejects duplicate values and limits each run to 256 cases.

~~~sh
python generate.py plan --config my-sweep.json --out second-preview
~~~

## Workflow

~~~mermaid
flowchart TD
    A[JSON sweep] --> B[Validate and write manifest]
    B --> C[Plan ends here]
    B --> D[Build a fresh sphere model]
    D --> E[Save and reopen]
    E --> F[Check geometry and parameters]
    F --> G[Optional centre field check]
    G --> H[Move accepted inputs to blank]
    H --> I[Record status and SHA-256]
~~~

[Validation results, assumptions and troubleshooting](docs/validation.md)

## Tests and privacy

~~~sh
python -m unittest discover -s tests -v
~~~

The GitHub Actions workflow runs the Python tests and planning example on Windows and Linux. Live checks require COMSOL. Only synthetic settings are included. The generator builds from Java source and never loads an external research template. Keep private configs and output directories outside this repository. Local logs can contain absolute paths.
