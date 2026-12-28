FROM node:20-alpine AS deps
WORKDIR /app
# Rede do servidor de build oscila e o npm ci caia por timeout (exit 152).
# IPv4 primeiro (IPv6 quebrado trava o download), mais tentativas/tempo de espera,
# cache do npm entre builds e ate 3 tentativas do npm ci inteiro.
ENV NODE_OPTIONS=--dns-result-order=ipv4first \
    npm_config_fetch_retries=6 \
    npm_config_fetch_retry_mintimeout=20000 \
    npm_config_fetch_retry_maxtimeout=120000 \
    npm_config_fetch_timeout=600000 \
    npm_config_audit=false \
    npm_config_fund=false \
    npm_config_update_notifier=false
COPY package*.json ./
RUN --mount=type=cache,target=/root/.npm \
    for attempt in 1 2 3; do \
      npm ci --prefer-offline && exit 0; \
      echo "npm ci falhou (tentativa $attempt), tentando de novo em 20s..."; \
      rm -rf node_modules; sleep 20; \
    done; \
    exit 1

FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3000
COPY --from=builder /app/package*.json ./
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/next.config.ts ./next.config.ts
COPY --from=builder /app/next-env.d.ts ./next-env.d.ts
COPY --from=builder /app/tsconfig.json ./tsconfig.json
EXPOSE 3000
CMD ["npm", "run", "start"]
