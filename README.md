# Whiled Cat

*A little factory for very hungry cats.*

Whiled Cat is a small factory-building game made with Python and Pygame. Start with a little space and build a production line that turns tuna and salmon into canned cat food. Get the machines working, keep them powered, and ship the finished cans to earn money.

## Gameplay

You can build fish suppliers, conveyors, splitters, a cutter, a cooker, a can filler, generators, and a sales dock. Arrange them however you like, but make sure the machines are connected in the right order and have enough power.

As your factory earns money, you can expand the floor and make room for a bigger production line. The factory cat will also give you a few tips along the way.

## Run it locally

You'll need Python 3.10 or newer.

Clone the project:

```bash
git clone https://github.com/tsmp60/WhiledCat.git
cd WhiledCat
```

Create and activate a virtual environment.

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the dependencies and start the game:

```bash
python -m pip install -r requirements.txt
python main.py
```

On Linux, you can also use the included script. It creates the virtual environment, installs the dependencies, and launches the game:

```bash
chmod +x run_linux.sh
./run_linux.sh
```

## Play in a browser

Whiled Cat also has Pygbag support. To run it in your browser locally, activate the virtual environment and run this from the project folder:

```bash
python -m pygbag .
```

## Controls

| Action | Control |
| --- | --- |
| Start the game | `Enter` |
| Select a building | Click it in the Build panel, or press its number key |
| Place a building | Left-click an empty tile |
| Remove a building | Right-click a tile, or select **Remove building** |
| Rotate the selected building | `R` or the **Rotate** button |
| Select the remove tool | `Backspace` or `Delete` |
| Pause / resume | `Esc` or `Space` |

Number keys select buildings:

| Key | Building |
| --- | --- |
| `1` | Tuna source |
| `2` | Salmon source |
| `3` | Sales dock |
| `4` | Conveyor |
| `5` | 3-way splitter |
| `6` | 4-way splitter |
| `7` | Fish cutter |
| `8` | Fish cooker |
| `9` | Can filler |
| `0` | Generator |

## Built with

- Python
- [Pygame CE](https://pyga.me/)
- [Pygbag](https://pypi.org/project/pygbag/)

---

Still a work in progress. More machines and features may come in future updates.
