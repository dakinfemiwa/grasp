FROM node:22-alpine

WORKDIR /srv/web

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# NEXT_PUBLIC_* values are inlined at build time, so they are build args.
# So is API_PROXY_TARGET: `next build` writes the /api-proxy destination into its routes.
# The Clerk secret key is NOT baked in; it is supplied at runtime.
ARG NEXT_PUBLIC_API_URL=/api-proxy
ARG API_PROXY_TARGET=http://127.0.0.1:8000
ARG NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    API_PROXY_TARGET=$API_PROXY_TARGET \
    NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=$NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY
RUN npm run build

USER node
EXPOSE 3000
CMD ["npm", "run", "start"]
