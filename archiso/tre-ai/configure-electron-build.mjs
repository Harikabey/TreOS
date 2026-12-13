import fs from 'node:fs';

const packagePath = process.argv[2];
if (!packagePath) throw new Error('Usage: configure-electron-build.mjs <package.json>');

const packageJson = JSON.parse(fs.readFileSync(packagePath, 'utf8'));
if (!packageJson.devDependencies?.electron || !packageJson.devDependencies?.['electron-builder']) {
  throw new Error('Tre AI must declare electron and electron-builder as development dependencies.');
}
if (packageJson.scripts?.['electron:build'] !== 'npm run build && electron-builder --publish never') {
  throw new Error('Tre AI electron:build script is missing or unexpected.');
}
packageJson.build ??= {};
packageJson.build.linux ??= {};
packageJson.build.linux.icon = 'treos-logo.png';
packageJson.build.directories = {
  ...packageJson.build.directories,
  output: 'electron-build',
};
fs.writeFileSync(packagePath, `${JSON.stringify(packageJson, null, 2)}\n`);
