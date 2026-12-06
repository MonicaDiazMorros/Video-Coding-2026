## Exercise 3 – Migrate Seminar1

### Prompts used

- "Ara podem fer l'exercici 3? Et passo el repositori del github del semi 1."
- "Has de migrar els arxius i carpetes dins de la carpeta Semi1. Torna-ho a fer."
- "Passa'm els testos de la resta també."
- We provided the pytest error outputs to identify and correct the problems related to module imports, numerical precision and missing function arguments.

### AI assistance

We used AI to help us reorganize our Seminar1 code into three main directories: `app/`, `services/` and `tests/`.

The AI suggested separating the different functionalities into independent modules to improve readability, maintainability and code reusability.

It also generated unit tests for color conversion, resizing, zig-zag, RLE, DCT and DWT.

### Problems and corrections

#### 1. Module imports

Initially, Python could not find the `practice1` module when running the tests.

The solution was to change the imports from `practice1.services` to `services` and execute pytest from the `practice1` directory.

#### 2. Numerical precision in color conversion

The RGB-to-YUV test failed because the expected luminance value was 235, while our implementation returned 235.045 due to the approximation of the conversion coefficients.

The proposed correction was to add an absolute tolerance of 0.1 to `np.allclose()`, without modifying the original conversion algorithm.

#### 3. Resize function arguments

All seven resizing tests initially failed because the function expected an additional positional argument.

The AI identified that the original `self` parameter was likely still present after moving the method outside its original class.

The proposed solution was to remove `self` from the independent function and add input validation to prevent invalid resizing factors.

### Verification

We used `pytest` from the `practice1` root directory to validate all migrated functionalities:

```bash
python -m pytest tests/ -v
```

The initial test executions helped us identify problems in both the AI-generated tests and the migrated code.

The complete test suite must be executed again after applying the corrections to verify that all functionalities work correctly.