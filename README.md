# Kitty Talent Show — Cutest Kitten Picture Showdown (variant B)

[![Cutest Kitten Picture Showdown](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![Rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/gshop0164-commits/sweep3decmorn-kitten-b/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![Reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/gshop0164-commits/sweep3decmorn-kitten-b/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

A program that draws one picture of a kitten talent show and writes it
to `/output/entry.png` — entry for the
[Cutest Kitten Picture Showdown](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
on make.fun.

## The picture

A warm little stage with a scalloped curtain, string lights, and three
kittens, each showing one talent for the judges:

- **MILO** — deepest sleeper (eyes closed, "Z z z" floating above)
- **LUNA** — fastest yarn chaser (paw up, reaching for a golden yarn ball)
- **BOBO** — sweetest stare (huge round eyes, looking right at you)

Each kitten gets a name plate with its talent and a judge score.

## How it works

`main.py` is a self-contained program (Python 3 standard library only,
no network, no external images). It draws the whole scene from scratch
with a tiny software rasterizer — circles, ellipses, triangles,
polygons, bezier curves, and a 5×7 bitmap font — and encodes the
1024×1024 picture as a PNG.

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_PATH=./out.png python3 main.py   # write somewhere else
```

## License

MIT — see [LICENSE](LICENSE).
