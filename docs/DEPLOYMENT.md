# Local Serving & Deployment

## Local Development Server

1. Build the integrated graph and web interfaces from the repository root:

```sh
python Queries/build_integrated_graph.py
python Queries/build_graph_explorer.py
python Queries/build_atlas_product.py
```

2. Start the local server:

```sh
python Queries/serve_demo.py --port 8767
```

3. Open in your browser:
   - **Places & Stories Atlas**: `http://127.0.0.1:8767/atlas.html`
   - **Graph Explorer & Conversational Chat**: `http://127.0.0.1:8767/graph_explorer.html#chat`
   - **Review Desk**: `http://127.0.0.1:8767/review.html`

> **Note:** Serving over HTTP (`serve_demo.py`) is required for fetching region boundary GeoJSON files and calling `/api/places` and `/api/chat`.

## Static Deployment (Vercel)

See [Queries/VERCEL_DEPLOYMENT.md](../Queries/VERCEL_DEPLOYMENT.md) for full details. From the repository root:

```sh
python Queries/prepare_vercel_site.py
vercel login
vercel deploy outputs/vercel-site --prod
```

The preparation script packages the generated explorer, compressed graph script, and gzip-compressed spatial layers under `outputs/vercel-site/` (ignored by Git) so it stays within Vercel Hobby's 100 MB upload limit.
