# Releasing

1. Update the version in `app/updates.py` (the app compares it with the latest
   release, and the workflow stops if it doesn't match the tag), in
   `pyproject.toml` and the defaults in
   `packaging/linux/*.sh`, `packaging/macos/build.sh`,
   `packaging/windows/build.ps1`, `packaging/windows/keyclick.iss` and
   `packaging/keyclick.spec`.
2. In `CHANGELOG.md`, rename **Unreleased** to the new version and date, and
   add an empty **Unreleased** section above it. Update the compare links.
3. Commit, then tag and push:

   ```bash
   git tag v1.0.4
   git push origin main v1.0.4
   ```

4. The **Release** workflow builds the `.deb`, `.tar.gz`, macOS `.dmg` and
   Windows installer and publishes a GitHub Release with the changelog entry as
   its notes. The website's download buttons link to
   `releases/latest/download/keyclick.deb` and `keyclick-linux.tar.gz`, so they
   pick up the new release automatically.

To rebuild a release without a new tag, run the workflow from the **Actions**
tab with **Run workflow** and enter the version.
