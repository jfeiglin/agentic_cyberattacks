// Stage only the public artifacts. The standalone chart archive retains its own index.
import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises'

const input = '../build/visuals/'
const out = '../build/atlas-assets/'
await mkdir(out + 'flags', { recursive: true })
const atlas = JSON.parse(await readFile(input + 'atlas.json', 'utf8'))
const library = await readFile(input + 'index.html', 'utf8')
const files = [...library.matchAll(/href="([\w-]+\.(?:svg|png|csv))"/g)].map((m) => m[1])
for (const file of ['atlas.json', 'dashboard.json', 'world.json', ...files]) {
  await copyFile(input + file, out + file)
}
// The chart library page is gone. Its image and data files stay at the same addresses.
await writeFile(
  out + 'charts.html',
  `<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>AI Cyberattack Atlas</title>
<link rel="canonical" href="./">
<script>location.replace('./' + location.hash)</script>
<noscript><meta http-equiv="refresh" content="0; url=./"></noscript>
<p><a href="./">Go to the AI Cyberattack Atlas</a></p>
</html>
`,
)
const flags = 'node_modules/flag-icons/'
for (const code of new Set(Object.values(atlas.iso2))) {
  const file = code.toLowerCase() + '.svg'
  await copyFile(flags + 'flags/4x3/' + file, out + 'flags/' + file)
}
for (const [path, name] of [
  [flags, 'flags'],
  ['node_modules/@fontsource-variable/inter/', 'inter'],
  ['node_modules/@fontsource/ibm-plex-mono/', 'plex'],
]) {
  await copyFile(path + 'LICENSE', out + name + '-license.txt')
}
