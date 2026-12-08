# DDR Software

Data processing and plotting tools for DDR4 performance evaluation on Alveo U200.

The FPGA generates DDR read/write requests. Vivado VIO starts the benchmark,
ILA captures the performance counters, and Python processes the exported data.

Hardware project: [ddr-hardware](https://github.com/wangzifan569/ddr-hardware).

## Table of Contents

- [Software Installation](#software-installation)
- [Test Configuration](#test-configuration)
  - [Simulation data](#simulation-data)
  - [Board data](#board-data)
- [Test Parameters](#test-parameters)
  - [Simulation parameters](#simulation-parameters)
  - [Board parameters](#board-parameters)
- [Example Commands](#example-commands)
  - [Generate simulation figures](#generate-simulation-figures)
  - [Calculate board bandwidth](#calculate-board-bandwidth)
- [Benchmark Results](#benchmark-results)
  - [Simulation throughput](#simulation-throughput)
  - [Board throughput](#board-throughput)
  - [Simulation versus board](#simulation-versus-board)
- [Be Careful](#be-careful)

## Software Installation

The following commands are executed in a Linux terminal.

1. Create the workspace:

   ```bash
   mkdir -p ~/ddr_sw
   ```

2. Open the workspace:

   ```bash
   cd ~/ddr_sw
   ```

3. Download the software repository:

   ```bash
   git clone https://github.com/wangzifan569/ddr-software.git
   ```

   Access to a private repository requires GitHub authentication.

4. Enter the software directory:

   ```bash
   cd ~/ddr_sw/ddr-software
   ```

5. Confirm that Python 3 is installed:

   ```bash
   python3 --version
   ```

6. Create a Python virtual environment:

   ```bash
   python3 -m venv .venv
   ```

   On Ubuntu/Debian, if the venv component is missing, install it and repeat
   this step:

   ```bash
   sudo apt-get install python3-venv
   ```

7. Activate the environment:

   ```bash
   source .venv/bin/activate
   ```

8. Install the plotting dependency:

    ```bash
    python -m pip install -r requirements.txt
    ```

9. Confirm that Matplotlib can be imported:

   ```bash
   python -c "import matplotlib; print(matplotlib.__version__)"
   ```

10. Confirm that the script and simulation data are present:

    ```bash
    ls -lh plot_mixed_sweep.py mixed_all_results.csv
    ```

11. Configure the input data as described in
    [Test Configuration](#test-configuration), then run the commands in
    [Example Commands](#example-commands).

## Test Configuration

### Simulation data

The simulation plotting tool uses these two files:

```text
ddr-software/
├── plot_mixed_sweep.py
└── mixed_all_results.csv
```

1. Keep the CSV in the same directory as the script. The script locates
   the input relative to its own file:

   ```python
   base = Path(__file__).resolve().parent
   with (base / "mixed_all_results.csv").open(newline="") as f:
       rows = list(csv.reader(f))
   ```

2. Use the original simulation CSV without adding a header.
   The script reads the following zero-based column indexes:

   | Column index | Meaning |
   |---|---|
   | 1 | Address mapping |
   | 2 | Burst size in bytes |
   | 3 | Stride in bytes |
   | 4 | Request count per direction |
   | 6 | Elapsed cycles |
   | 7 | Read throughput in MB/s |
   | 8 | Write throughput in MB/s |
   | 9 | Aggregate throughput in MB/s |
   | 10 | Read/write overlap cycles |

3. Run the plotting script. It checks numeric consistency before
   generating figures:

   ```bash
   python3 plot_mixed_sweep.py
   ```

4. Confirm that the terminal reports successful validation:

   ```text
   数值检查通过。图片已保存到：.../mixed_figures
   ```

### Board data

Board measurements are collected using Vivado 2025.1 and the companion
hardware project.

1. Program the U200 with the bitstream and matching debug probes file.

2. Open Hardware Manager and confirm that the MIG reports calibration
   success.

3. Open the VIO panel. Set `runEnable` to 0 and commit the output value,
   then set it to 1 and commit again to start an independent run.

4. Capture the status and counters using ILA. Check the following values:

   | Signal | Expected value |
   |---|---|
   | calib_complete | 1 |
   | user_rst | 0 |
   | done | 1 |
   | failed | 0 |

5. Confirm that the capture timestamp is fresh. Export the captured data
   using the **Vivado Tcl Console**:

   ```tcl
   write_hw_ila_data -csv_file {/path/to/new_capture.csv} \
       [upload_hw_ila_data [get_hw_ilas hw_ila_1]]
   ```

   Replace the output path with a new filename. `hw_ila_1` is the ILA name
   used in the verified session; use the actual name shown in your session.

6. Store the exported CSV files under `results/board/`. From the Linux
   terminal, list the saved measurements:

   ```bash
   ls -lh results/board/
   ```

The ILA exports and simulation CSV have different formats.
`plot_mixed_sweep.py` processes simulation data only.

## Test Parameters

### Simulation parameters

The current plotting script has no command-line options. It uses the
following settings:

| Parameter | Meaning | Current setting |
|---|---|---|
| Input file | Simulation records | mixed_all_results.csv |
| Mapping | Address mapping curves | BRC, RBC, RCB, RCBI |
| Burst size | Bytes per request | 64, 128, 256, 512 |
| Stride | Address increment between requests | 64 to 65536 bytes, powers of two |
| Request count | Requests per direction | 512 |
| Clock period | Used to validate throughput | 3332 ps |
| Output directory | Generated figures | mixed_figures |
| Output format | Figure formats | PNG and PDF |

The four-mapping sweep is simulation data. Board measurements below use RCB.

### Board parameters

| Parameter | Meaning | Verified setting |
|---|---|---|
| Board | Target card | Alveo U200 |
| Vivado version | Programming and debug tool | 2025.1 |
| AXI width | Payload per beat | 512 bits / 64 bytes |
| User clock | Counter clock | Approximately 300 MHz |
| Mapping | DDR address mapping | ROW_COLUMN_BANK (RCB) |
| Traffic | Benchmark operation | Concurrent read/write |
| Burst size | Bytes per request | 512 |
| Request count | Requests per direction | 512 |
| Stride | Address increment between requests | 512 or 65536 bytes |
| Repetitions | Independent runs per configuration | 2 |

These settings describe the FPGA benchmark. Changing the plot does not
change the FPGA traffic configuration.

The total measured payload per run is:

```text
Read:  512 requests × 512 bytes = 262144 bytes
Write: 512 requests × 512 bytes = 262144 bytes
Total:                          524288 bytes
```

Prefill and subsequent data verification are outside the performance
measurement window.

## Example Commands

Run the following commands from the software repository root.

### Generate simulation figures

1. Activate the Python environment:

   ```bash
   source .venv/bin/activate
   ```

2. Validate the simulation data and generate the figures:

   ```bash
   python3 plot_mixed_sweep.py
   ```

3. List the generated files:

   ```bash
   ls -lh mixed_figures/
   ```

   The script produces the following PNG/PDF pairs:

   | Measurement | Filename prefix |
   |---|---|
   | Read throughput | mixed_read_four_panels |
   | Write throughput | mixed_write_four_panels |
   | Aggregate throughput | mixed_total_four_panels |

   Each figure contains four panels corresponding to the four burst sizes.
   No graphical desktop is required.

### Calculate board bandwidth

For the 65536-byte-stride measurement with 15698 elapsed cycles, calculate
aggregate read-plus-write bandwidth as follows:

```bash
python3 - <<'PY'
total_bytes = 2 * 512 * 512
clock_hz = 300_000_000
cycles = 15698

bandwidth = total_bytes * clock_hz / cycles / 1_000_000_000
print(f"Aggregate throughput: {bandwidth:.2f} GB/s")
PY
```

Expected output:

```text
Aggregate throughput: 10.02 GB/s
```

The calculation uses a shared elapsed-time window for read and write.

## Benchmark Results

### Simulation throughput

The following figures show the existing simulation sweep.

#### Aggregate throughput

![Aggregate simulation throughput](mixed_figures/mixed_total_four_panels.png)

#### Read throughput

![Read simulation throughput](mixed_figures/mixed_read_four_panels.png)

#### Write throughput

![Write simulation throughput](mixed_figures/mixed_write_four_panels.png)

Each panel compares address mappings and strides at a fixed burst size.
The read, write and aggregate plots use the same underlying records.

### Board throughput

Measured on Alveo U200 on 2026-12-07 using RCB mapping.
All bandwidth figures are aggregate read-plus-write bandwidth in decimal
GB/s, calculated using approximately 300 MHz.

| Burst size (bytes) | Stride (bytes) | Run | Elapsed cycles | Bandwidth (GB/s) | done | failed |
|---|---|---|---|---|---|---|
| 512 | 512 | 1 | 9334 | 16.85 | 1 | 0 |
| 512 | 512 | 2 | 9316 | 16.88 | 1 | 0 |
| 512 | 65536 | 1 | 15698 | 10.02 | 1 | 0 |
| 512 | 65536 | 2 | 15838 | 9.93 | 1 | 0 |

Raw measurement files are stored in `results/board/`:

- u200_rcb_20261207_030557.csv
- u200_rcb_20261207_032826.csv
- u200_rcb_s65536_20261207_060453.csv
- u200_rcb_s65536_20261207_060956.csv

#### Observations

- All four runs completed without an error reported by the benchmark.
- The 512-byte stride achieved approximately 16.85–16.88 GB/s.
- The 65536-byte stride achieved approximately 9.93–10.02 GB/s.
- Increasing the stride reduced throughput for these configurations.
  These measurements alone do not establish the DDR scheduling cause.

### Simulation versus board

| Burst size (bytes) | Stride (bytes) | Simulation cycles | Board run 1 | Board run 2 |
|---|---|---|---|---|
| 512 | 512 | 9252 | 9334 | 9316 |
| 512 | 65536 | 15656 | 15698 | 15838 |

#### Observations

- Board cycle counts were within approximately 1.2% of the corresponding
  simulation counts.
- Both simulation and board measurements show longer execution time for
  the 65536-byte stride.
- Simulation throughput validation uses 3332 ps per cycle. Board bandwidth
  calculations use approximately 300 MHz.

## Be Careful

1. Current board verification covers the two configurations listed above.
   The full simulation sweep has not been verified on the board.
2. Simulation CSV and raw ILA CSV use different formats. Do not use an
   ILA export as input to the simulation plotting script.
3. A fresh ILA capture does not automatically mean a new benchmark run.
   Start an independent run through VIO when collecting repeat measurements.
4. Uploading data from an unarmed ILA can return previously captured data.
   Check the capture timestamp.
5. Read and write counters cover a shared interval. Do not add their elapsed
   cycles when calculating aggregate bandwidth.
6. Aggregate bandwidth counts both read and write payload. Use the same
   measurement definition when comparing projects.
7. GB/s and GiB/s are different units. Convert units before comparing values.
8. Numeric validation in the plotting script checks calculation consistency;
   it does not replace hardware data verification.
