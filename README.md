# Our Little Date — A Whole Day With You

A romantic, interactive 3D date itinerary built as a static website. The miniature scene is generated in-browser with Three.js. It supports drag-to-orbit, zoom, auto-rotation, fullscreen, and selecting itinerary stops.

## Publish with GitHub Pages

The repository includes a GitHub Actions workflow that deploys the website after every push to `main`.

In repository **Settings → Pages**, choose **GitHub Actions** as the build and deployment source if Pages is not already configured. Then open **Actions** and check the latest “Deploy romantic date website” run.

## Customize

Edit `index.html` to change itinerary times, labels, descriptions, and the 3D scene. Three.js and OrbitControls are loaded from jsDelivr.
