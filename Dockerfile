# The game as a small web server, for Fly.io or anywhere that runs containers: docs/deploy.md
FROM node:22-alpine AS build
WORKDIR /app
COPY . .
RUN node tools/build_site.mjs _site

FROM node:22-alpine
WORKDIR /app
COPY --from=build /app/_site ./_site
COPY tools/serve.mjs ./serve.mjs
ENV NODE_ENV=production PORT=8080
USER node
EXPOSE 8080
CMD ["node", "serve.mjs", "_site"]
