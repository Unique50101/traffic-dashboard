# Traffic Dashboard

A GitHub Action that archives daily repository traffic and generates a dashboard you can embed in a README.

![Sample dashboard with daily charts for page views, visitors, clones, and cloners plus top referrers and popular pages](assets/dashboard.svg)

The preview uses sample data. The action saves daily counts to JSON so you can keep them beyond GitHub’s 14-day window. The SVG displays the latest 14 days with separate charts and GitHub’s deduplicated window totals.

## Install

1. Create a fine-grained personal access token scoped to your repository with **Administration: Read-only**. Save it as the Actions secret `TRAFFIC_TOKEN`. See [GitHub’s traffic API permissions](https://docs.github.com/en/rest/metrics/traffic).
2. Copy [the workflow](assets/refresh.yml) to `.github/workflows/traffic-dashboard.yml` on your default branch. The example commits updates to that branch. If your branch rules require pull requests, adapt the publishing step to your rules.
3. Open **Actions → Refresh traffic dashboard → Run workflow**. After the first successful run, add this line to your README.

   ```markdown
   ![Repository traffic dashboard](traffic/dashboard.svg)
   ```

The schedule runs at minute 17 each hour. GitHub updates views and full clones hourly and referrers and popular pages daily. Actions scheduling and README caching can delay what readers see. See [GitHub’s traffic documentation](https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-traffic-to-a-repository).

## Data visibility

The sample workflow commits traffic counts, referrer names, and popular paths. In a public repository, those outputs and their commit history are public. Keep the output in a restricted repository if your traffic should remain private. The token stays in the Actions secret and is used only to call GitHub’s API.

## Development

Run `python3 -m unittest -v` and regenerate the sample with `python3 traffic.py --demo --output assets`. Python 3’s standard library handles collection and rendering.

The [github-traffic-archive](https://github.com/HafidIdrissi/github-traffic-archive) project inspired the archival use case. Traffic Dashboard uses its own collector and SVG renderer.

## License

[MIT](LICENSE).
