# datadict

<!-- badges: start -->
<!-- badges: end -->

datadict is a thin R wrapper around the [`data-dict`](https://data-dict.tidyverse.org)
command line tool. It validates a dataset against a `data-dict.yaml` data
dictionary and reports the findings as a self-contained HTML report. The
validation itself is done by the `data-dict` binary; this package finds it,
runs it, and hands you the report.

## Installation

``` r
# Install the released version from CRAN
install.packages("datadict")

# Or the development version from GitHub:
# install.packages("pak")
pak::pak("tidyverse/data-dict/r")
```

The package does not include the `data-dict` binary. Download it once with:

``` r
datadict::dd_install()
```

This verifies the release's checksum and stores the binary in your user cache
directory. If you already have `data-dict` installed some other way (for
example `uv tool install data-dict-yaml`, see the
[install guide](https://data-dict.tidyverse.org/install.html)), datadict uses
the copy on your `PATH`. To use a specific binary, set the `DATA_DICT`
environment variable to its path; `dd_path()` shows which one will be used.

## Example

Point `dd_validate_data()` at a directory holding a `data-dict.yaml` file and
the parquet files it describes:

``` r
library(datadict)

dd_validate_data("inst/data")
```

This writes an HTML report and opens it in a browser. A dataset that fails
validation is not an R error: the report is the point, so check the returned
`status` to see whether the run passed.
