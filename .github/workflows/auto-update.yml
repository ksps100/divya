name: Auto Update diya.m3u

on:
  schedule:
    - cron: "30 0 * * *"   # Daily at 6:00 AM IST
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update-playlist:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Update diya.m3u URLs
        run: python update_diya.py

      - name: Commit if changed
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add diya.m3u
          if git diff --staged --quiet; then
            echo "No changes"
          else
            git commit -m "Auto-update diya.m3u"
            git push
          fi
