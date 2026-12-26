# Frontend architecture

The Next.js App Router delegates to feature components. TanStack Query owns fetched sessions, reports and progress. Voice hooks handle microphone lifecycle, PCM conversion and playback. The shared API client handles demo credentials and derives response types from generated OpenAPI. Theme and user input state live in the browser.
