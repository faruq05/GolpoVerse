# GolpoVerse brand

Concept: magical storytelling meets modern audio. Tagline: **Read · Listen · Feel**.

## Palette

| Name | Hex | Use |
|---|---|---|
| Deep Purple | `#4B1D96` | Primary brand, headings in light mode, player card |
| Royal Purple | `#7C3AED` | Buttons, links, highlights |
| Golden Amber | `#F6B73C` | Progress indicators, active states, focus ring |
| Cream | `#FFF7E6` | Light backgrounds, text on dark |
| Indigo Night | `#1F1B4D` | Dark mode background, player background |
| Soft Lavender | `#D8C4FF` | Secondary surfaces, line progress, selected lines |

Colours are defined once as CSS variables in `web-ui/src/styles.css`, `extension/player/player.html`
and `extension/options/options.html`.

## Logo and icons

- Source: the app tile from the brand board (`packaging/brand/app-icon-master.png`, rounded, 206 px).
  The brand board is 1536 px wide, so the 512 px master is upscaled. Replace it with a vector or
  larger export when the designer has one.
- `packaging/GolpoVerse.ico`: the Windows icon (16 to 256 px). Used for the exe, the installer, shortcuts
  and the uninstaller.
- `extension/icons/` (16, 48, 128 px): the toolbar and extension page icons.
- `web-ui/public/logo.png` and `apple-touch-icon.png`: the page icon and the header logo.

## Wordmark

Set "GolpoVerse" in Georgia (a free system font) in Deep Purple, with the tagline in Royal Purple.
The brand board's wordmark is an image; use it as the logo once a clean export is available.
