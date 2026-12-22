// Stage only the public artifacts. The standalone chart archive retains its own index.
import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises'

const input = '../build/visuals/'
const out = '../build/atlas-assets/'
await mkdir(out + 'flags', { recursive: true })
const atlas = JSON.parse(await readFile(input + 'atlas.json', 'utf8'))
const library = await readFile(input + 'index.html', 'utf8')
const files = [...library.matchAll(/href="([\w-]+\.(?:svg|png|csv))"/g)].map((m) => m[1])
for (const file of ['atlas.json', 'world.json', ...files]) {
  await copyFile(input + file, out + file)
}
await writeFile(out + 'charts.html', library.replace('<header>', '<header><a href="./">← Atlas</a>'))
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
