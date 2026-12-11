# Free cloud hosting

For a no-cost graduation demo, use an Oracle Cloud Always Free Ampere A1 VM in an eligible home region. The 2 OCPU and 12 GB Always Free allocation can run the existing FastAPI, PostgreSQL and Nginx stack together. Oracle can reclaim idle instances and capacity varies by region. Use fictional statements for the public demo and keep an off-host database backup.

The prebuilt deployment bundle serves the verified Flutter Web release on either ARM64 or x86-64. Its backend builds on the server using the Python lockfile. This avoids rebuilding Flutter on the cloud VM.

Once the VM and its public address are available, point the chosen hostname in your student domain to that address. Follow DEPLOYMENT.md for HTTPS and environment variables. Run Compose from the extracted bundle directory.

```sh
docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.release.yml up --build -d
```

The production overlay expects the certificate and private key in TLS_DIRECTORY. Keep PostgreSQL private within the Compose network.

For Let's Encrypt webroot validation, host the challenge files in `./acme/.well-known/acme-challenge`. Before starting the HTTPS overlay for the first time, serve only that directory on HTTP using a temporary Nginx container. Use the absolute `./acme` path as Certbot's webroot. After issuing the certificate, copy its full chain and private key into `TLS_DIRECTORY`, stop the temporary container, and start the HTTPS overlay. For unattended renewal, configure a Certbot deploy hook to copy the renewed files and reload the Nginx container. The production configuration serves the challenge directory over HTTP and redirects regular traffic to HTTPS.

See [Implementation status](../IMPLEMENTATION_STATUS.md#baseeraai-public-deployment) for the live BaseeraAI host and its renewal configuration.

- [Oracle Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- [GitHub Student Developer Pack domain and hosting offers](https://education.github.com/pack)
