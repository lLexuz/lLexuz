name: Update activity

on:
  schedule:
    - cron: "0 0 * * *"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Generate stats SVGs
        env:
          GH_USER: ${{ github.repository_owner }}
          GH_TOKEN: ${{ secrets.PROFILE_TOKEN }}
        run: python3 scripts/generate_stats.py

      - name: Generate snake SVGs
        uses: Platane/snk/svg-only@v3
        with:
          github_user_name: ${{ github.repository_owner }}
          github_token: ${{ secrets.PROFILE_TOKEN }}
          outputs: |
            output/snake-light.svg?palette=github-light&color_snake=#e0525b&color_dots=#f4f4f5,#d4d4d8,#a1a1aa,#52525b,#18181b
            output/snake-dark.svg?palette=github-dark&color_snake=#e0525b&color_dots=#1c1c1e,#2b2b2b,#52525b,#9ca3af,#f2f2f2

      - name: Push to output branch
        uses: crazy-max/ghaction-github-pages@v4
        with:
          target_branch: output
          build_dir: output
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
