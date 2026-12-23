# Deploying the demo app on Render

The repository includes a Render Blueprint in `render.yaml`. It creates a free
Flask web service and a free PostgreSQL database in Singapore.

1. Merge the deployment pull request into `fix`.
2. In Render, choose **New > Blueprint** and connect this GitHub repository.
3. Select the `fix` branch and review the resources before creating them.
4. When prompted, set `INITIAL_ADMIN_USERNAME` and a unique
   `INITIAL_ADMIN_PASSWORD` with at least 12 characters. Enter these only in
   Render's dashboard; do not commit them or send them in chat.
5. After the deploy succeeds, open the service's `onrender.com` URL.

This deployment starts with a new database; it does not copy data from the
local SQL Server. The startup command creates the schema and initial admin
account. No default admin password is used.

This is a temporary demo setup. Free web services sleep after 15 minutes
without traffic, so the first request can take about a minute. Free PostgreSQL
databases expire after 30 days. Do not store real customer data in this
deployment. Uploaded product images are also on an ephemeral filesystem and
can disappear after a restart or redeploy.
