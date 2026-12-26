# Deployment

## First deploy

1. Push this repo to GitHub, including `uv.lock` and `gateway/`.
2. In Vercel, choose **Add New > Project** and import the repo. No build settings are needed.
3. Add the [environment variables](configuration.md#environment-variables) for the Production environment.
4. Deploy.
5. Check it:

   ```bash
   curl https://YOUR-APP.vercel.app/health/liveliness
   curl https://YOUR-APP.vercel.app/v1/models -H "Authorization: Bearer sk-xxx"
   ```

If you see a Vercel login page, turn off **Settings > Deployment Protection** for that deployment. The gateway still checks keys itself.

You can also deploy without GitHub by running `npx vercel --prod` from this folder.

## Updating

Every change needs a new deployment, because a running deployment never changes.

| You changed | What to do |
| --- | --- |
| `litellm_config.yaml` or code | Push to `main`. Vercel deploys it automatically. |
| An environment variable, such as `CLIENT_API_KEYS` | Redeploy from the **Deployments** tab. Nothing happens until you do. |

Each deployment runs a full build that installs the dependencies again. The old version keeps serving until the new one is ready, and stays live if the build fails.

A successful build does not prove the app starts: a bad key setup or config only fails on the first request. Run `uv run pytest` before you push, and check `/v1/models` after.

To save deployments, group several changes into one push. Pushes to other branches also create (preview) deployments.

## Rolling back

Use **Instant Rollback** in Vercel. Hobby can go back to the previous production deployment only. A rollback also brings back that deployment's old environment variables, including any user keys you have since removed.

## Hobby plan limits

Checked in December 2026. See Vercel's [limits](https://vercel.com/docs/limits) and [Hobby plan](https://vercel.com/docs/plans/hobby) pages for current values. They are shared by all projects on your account.

| Limit | Hobby |
| --- | --- |
| Deployments | 100 per day |
| Builds at once | 1, the rest wait in a queue |
| Build time | 45 minutes each |
| Active CPU | 4 hours per month |
| Provisioned memory | 360 GB-hours per month |
| Function calls | 1,000,000 per month |
| Time per request | 300 seconds |
| Runtime logs | Kept for 1 hour |

For this project, CPU and memory are likely to run out before deployments do. Starting LiteLLM uses several seconds of CPU, and memory counts while a request waits for the provider. Check the **Usage** page in Vercel during your first week.

If you go over, Vercel can pause the feature, usually until 30 days have passed.
