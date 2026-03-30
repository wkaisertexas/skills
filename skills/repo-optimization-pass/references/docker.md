# Docker

- Add a `.dockerignore` if the repo builds Docker images without one, especially to avoid sending `.git` and other large local artifacts into the build context.
- Consider multi-stage or builder Dockerfiles to reduce final image size.
- Prefer read-only container filesystem settings for services when the runtime model supports it.
- Keep Docker cleanup changes separate from application behavior changes.
