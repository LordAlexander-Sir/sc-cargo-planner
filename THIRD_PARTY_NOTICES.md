# Third-party notices

## sc-cargo.space — cargo grid layouts and positions

Most per-ship cargo grid sizes in `index.html` (the `LAYOUTS` block, written by
`scripts/refresh_grids.py`) come from the Star Citizen Wiki API. The ships listed in
`LAYOUTS_SCC`, which the wiki has no grids for, come from the grid files in
[sccargospace/sc-cargo.space](https://github.com/sccargospace/sc-cargo.space) (`src/grids/`).
The grid positions in the `GRID_SPOTS` block come from the same files (the RSI Galaxy's are
adjusted by hand). Both are used under the MIT License:

```
MIT License

Copyright (c) 2026 sccargospace

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
