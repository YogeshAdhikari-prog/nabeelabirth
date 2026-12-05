import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Try the Look — Runway", layout="wide")

HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#ffffff">
  <title>Try the Look — Runway</title>
  <meta name="description" content="Six looks, styled head to toe. Explore the runway, isolate a look, and tap a pin to see the piece.">
  <link rel="preload" as="image" href="https://reel-ref-try-the-look.vercel.app/assets/model-1-640.webp" fetchpriority="high">
  <style>
    @font-face {
      font-family: Inter;
      src: url("https://reel-ref-try-the-look.vercel.app/assets/inter-600.woff2") format("woff2");
      font-weight: 600;
      font-style: normal;
      font-display: swap;
    }

    :root {
      color-scheme: light;
      --font-body--family: Helvetica, Arial, sans-serif;
      --font-body--weight: 400;
      --font-heading--family: Helvetica, Arial, sans-serif;
      --font-heading--weight: 400;
      --color-primary-button-background: #151413;
      --color-primary-button-text: #fff;
      --style-border-radius-buttons-primary: 0px;
      --rw-header-h: 88px;
    }

    *, *::before, *::after { box-sizing: border-box; }

    html, body {
      margin: 0;
      padding: 0;
      max-width: 100%;
      font-family: Helvetica, Arial, sans-serif;
      font-weight: 400;
      color: #151413;
      background: #fff;
    }

    body { overflow-x: hidden; }

    button, input, select { font: inherit; color: inherit; }
    a { color: inherit; text-decoration: none; }
    button, a { -webkit-tap-highlight-color: transparent; }

    button:focus-visible, a:focus-visible {
      outline: 2px solid #151413;
      outline-offset: 4px;
    }

    [hidden] { display: none !important; }

    .site-header {
      height: 88px;
      padding: 0 40px;
      display: flex;
      align-items: center;
      gap: 32px;
      border-bottom: 1px solid #e4e4e4;
      background: #fff;
      position: relative;
      z-index: 50;
    }

    .brand {
      margin-right: auto;
      display: inline-flex;
      align-items: center;
    }

    .brand img {
      display: block;
      width: 68px;
      height: 24px;
      object-fit: contain;
    }

    .site-header nav {
      display: flex;
      align-items: center;
      gap: 28px;
      font-size: 14px;
      font-weight: 600;
      font-family: Inter, Helvetica, Arial, sans-serif;
    }

    .site-header nav a {
      padding: 12px 0;
    }

    .site-header nav a:hover {
      text-decoration: underline;
      text-underline-offset: 4px;
    }

    #open-bag {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      min-width: 44px;
      min-height: 44px;
      padding: 0;
      background: none;
      border: 0;
      cursor: pointer;
    }

    #open-bag [data-cart-count] {
      font-size: 10px;
      font-variant-numeric: tabular-nums;
    }

    runway-section {
      display: block;
      position: relative;
      color: var(--rw-text, #151413);
      background: var(--rw-panel, #ffffff);
      font-family: var(--font-body--family, Helvetica, Arial, sans-serif);
      font-weight: var(--font-body--weight, 400);
      -webkit-font-smoothing: antialiased;

      --rw-stage: var(--rw-c-stage, #ffffff);
      --rw-panel: var(--rw-c-panel, #ffffff);
      --rw-text: var(--rw-c-text, #151413);
      --rw-head: var(--rw-c-text, #151413);
      --rw-muted: var(--rw-c-muted, #66625c);
      --rw-accent: var(--rw-c-accent, #0e0e0e);
      --rw-on-accent: var(--rw-c-on-accent, #ffffff);
      --rw-line: var(--rw-c-line, #c8c8c8);
      --rw-hf: var(--font-heading--family, inherit);
      --rw-hw: 400;

      --rw-h: var(--rw-h-d, 46px);
      --rw-sub: var(--rw-sub-d, 12px);
      --rw-label: var(--rw-label-d, 10px);
      --rw-chip: var(--rw-chip-d, 17px);
      --rw-ph: var(--rw-ph-d, 18px);
      --rw-pt-size: var(--rw-pt-size-d, 13px);
      --rw-price: var(--rw-price-d, 12px);
      --rw-opt: var(--rw-opt-d, 11px);
      --rw-total: var(--rw-total-d, 16px);
      --rw-thumb: var(--rw-thumb-d, 92px);
      --rw-panel-pad: var(--rw-panel-pad-d, 32px);
      --rw-model-h: 560px;

      --rw-btn-bg: var(--color-primary-button-background, #151413);
      --rw-btn-fg: var(--color-primary-button-text, #fff);
      --rw-btn-radius: var(--style-border-radius-buttons-primary, 0px);

      --rw-ease: cubic-bezier(.16, 1, .3, 1);
      --rw-ease-silk: cubic-bezier(.65, 0, .35, 1);
      --rw-ease-spring: cubic-bezier(.34, 1.56, .64, 1);
      --rw-ease-sheet: cubic-bezier(.32, .72, 0, 1);
      --rw-pin-base: .15s;
    }

    .rw__sticky {
      height: var(--rw-frame-h, calc(100svh - var(--rw-header-h, 88px)));
      min-height: 380px;
      display: flex;
      flex-direction: column;
    }

    .rw__grid {
      flex: 1 1 auto;
      min-height: 0;
      width: 100%;
      max-width: none;
      margin: 0 auto;
      display: grid;
      grid-template-columns: minmax(0, 1fr) var(--rw-panel-w, 380px);
      grid-template-rows: minmax(0, 1fr);
    }

    .rw__left {
      position: relative;
      display: flex;
      flex-direction: column;
      min-width: 0;
      min-height: 0;
      background: var(--rw-stage);
      overflow: hidden;
    }

    .rw__head {
      position: relative;
      z-index: 5;
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      gap: 24px;
      padding: 44px 56px 0;
    }

    .rw__intro {
      display: flex;
      flex-direction: column;
      gap: 12px;
      max-width: 640px;
    }

    .rw__title {
      margin: 0;
      font-family: var(--rw-hf);
      font-weight: var(--rw-hw);
      font-size: var(--rw-h);
      line-height: 1;
      letter-spacing: -0.02em;
      color: var(--rw-head);
    }

    .rw__sub {
      margin: 0;
      font-size: var(--rw-sub);
      line-height: 1.55;
      color: var(--rw-muted);
      max-width: 46ch;
    }

    .rw__sr {
      position: absolute;
      width: 1px;
      height: 1px;
      padding: 0;
      margin: -1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
    }

    .rw__stage {
      position: relative;
      flex: 1 1 auto;
      min-height: 0;
      width: 100%;
      touch-action: pan-y;
      user-select: none;
      cursor: grab;
      overflow: hidden;
      z-index: 0;
    }

    .rw__stage.is-dragging { cursor: grabbing; }
    .rw__stage:focus { outline: none; }
    .rw__stage:focus-visible { box-shadow: inset 0 0 0 2px var(--rw-accent); }

    .rw__actors {
      position: absolute;
      inset: 0;
      pointer-events: none;
    }

    .rw__model {
      position: absolute;
      left: 0;
      bottom: 0;
      transform-origin: 50% 100%;
      will-change: transform, opacity;
      opacity: 0;
      pointer-events: auto;
    }

    .rw__shadow {
      position: absolute;
      left: 58%;
      bottom: 0;
      width: 150%;
      height: clamp(14px, 9%, 46px);
      transform: translate(-50%, 50%);
      filter: blur(2px);
      background: radial-gradient(
        closest-side,
        rgb(20 16 12 / .30),
        rgb(20 16 12 / .14) 45%,
        rgb(20 16 12 / .04) 75%,
        rgb(20 16 12 / 0)
      );
      pointer-events: none;
    }

    .rw__figure {
      position: relative;
      height: var(--rw-model-h);
      aspect-ratio: var(--rw-ar, 0.5625);
    }

    .rw__art {
      position: relative;
      width: 100%;
      height: 100%;
      transform: translateY(calc(var(--rw-foot, 0) * 100%));
    }

    .rw__art img {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: contain;
      object-position: 50% 100%;
      pointer-events: none;
      user-select: none;
      opacity: 0;
    }

    .rw__art img.is-decoded { opacity: 1; }

    .rw__hit {
      position: absolute;
      inset: 0;
      z-index: 1;
      background: transparent;
      border: 0;
      border-radius: 24px;
      cursor: pointer;
      padding: 0;
    }

    .rw__hit:focus-visible {
      outline: 2px solid var(--rw-accent);
      outline-offset: 6px;
    }

    .rw__heroes {
      position: absolute;
      inset: 0;
      pointer-events: none;
      z-index: 1500;
    }

    .rw__hero {
      position: absolute;
      left: var(--rw-hx, 72%);
      bottom: var(--rw-hy, 30px);
      transform: translateX(-50%) scale(var(--rw-fs, 1));
      transform-origin: 50% 100%;
      opacity: 0;
      pointer-events: none;
    }

    .rw__hero.is-on {
      opacity: 1;
      pointer-events: auto;
    }

    .rw__morph { position: relative; }

    .rw__zoom {
      position: absolute;
      inset: 0;
      z-index: 1;
      background: transparent;
      border: 0;
      border-radius: 24px;
      cursor: zoom-in;
      padding: 0;
    }

    .rw__pins {
      position: absolute;
      inset: 0;
      z-index: 4;
      pointer-events: none;
    }

    runway-section.rw--popup .rw__hero .rw__pins { display: none !important; }

    .rw__pin {
      position: absolute;
      width: 44px;
      height: 44px;
      margin: -22px 0 0 -22px;
      padding: 0;
      border: 0;
      background: transparent;
      display: grid;
      place-items: center;
      cursor: pointer;
      pointer-events: auto;
      animation: rw-pin-in .45s var(--rw-ease-spring) calc(var(--pi, 1) * 70ms) both;
    }

    @keyframes rw-pin-in {
      from { opacity: 0; transform: scale(0.4); }
      to { opacity: 1; transform: scale(1); }
    }

    .rw__pin-dot {
      width: 24px;
      height: 24px;
      border-radius: 999px;
      display: grid;
      place-items: center;
      background: rgb(255 255 255 / .86);
      backdrop-filter: blur(6px);
      color: #151413;
      font-size: 11px;
      font-weight: 600;
      line-height: 1;
      font-variant-numeric: tabular-nums;
      box-shadow: 0 4px 14px -4px rgb(0 0 0 / .35);
      transition: transform var(--rw-pin-base) var(--rw-ease-spring), background-color .2s, color .2s;
    }

    .rw__pin:hover .rw__pin-dot,
    .rw__pin.is-active .rw__pin-dot {
      background: var(--rw-accent);
      color: var(--rw-on-accent);
      transform: scale(1.15);
    }

    .rw__pin::after {
      content: attr(data-tip);
      position: absolute;
      bottom: calc(100% + 2px);
      left: 50%;
      transform: translateX(-50%) translateY(4px);
      background: #151413;
      color: #fff;
      font-size: 11px;
      font-weight: 500;
      white-space: nowrap;
      padding: 4px 8px;
      border-radius: 4px;
      opacity: 0;
      pointer-events: none;
      transition: opacity .2s var(--rw-ease), transform .2s var(--rw-ease);
    }

    .rw__pin:hover::after,
    .rw__pin:focus-visible::after {
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }

    .rw__sweep {
      position: absolute;
      inset: 0;
      z-index: 1550;
      pointer-events: none;
      mix-blend-mode: soft-light;
      opacity: 0;
      background: linear-gradient(115deg, transparent 35%, rgb(255 255 255 / .45) 50%, transparent 65%);
    }

    .rw__sweep.is-sweeping {
      animation: rw-sweep 1.1s var(--rw-ease-silk) forwards;
    }

    @keyframes rw-sweep {
      0% { opacity: 0; transform: translateX(-40%); }
      40% { opacity: 1; }
      100% { opacity: 0; transform: translateX(40%); }
    }

    .rw__cursor {
      position: fixed;
      left: 0;
      top: 0;
      z-index: 2000;
      pointer-events: none;
      opacity: 0;
      transform: translate(-50%, -50%) scale(0.75);
      transition: opacity .25s var(--rw-ease), transform .35s var(--rw-ease);
    }

    .rw__cursor.is-on {
      opacity: 1;
      transform: translate(-50%, -50%) scale(1);
    }

    .rw__cursor-in {
      width: 68px;
      height: 68px;
      border-radius: 999px;
      background: rgb(21 20 19 / .88);
      backdrop-filter: blur(6px);
      color: #fff;
      display: grid;
      place-items: center;
      font-size: 11px;
      font-weight: 500;
      letter-spacing: .06em;
      text-transform: uppercase;
      position: relative;
      overflow: hidden;
    }

    .rw__cursor-label {
      grid-area: 1 / 1;
      transition: opacity .2s var(--rw-ease), transform .25s var(--rw-ease);
    }

    .rw__cursor-view {
      opacity: 0;
      transform: scale(0.8);
    }

    .rw__cursor.is-view .rw__cursor-drag {
      opacity: 0;
      transform: scale(0.8);
    }

    .rw__cursor.is-view .rw__cursor-view {
      opacity: 1;
      transform: scale(1);
    }

    .rw__walk {
      display: none;
    }

    .rw__controls {
      position: relative;
      z-index: 5;
      display: flex;
      align-items: center;
      gap: 20px;
      padding: 6px 44px 30px;
    }

    .rw__icon {
      position: relative;
      width: 44px;
      height: 44px;
      padding: 0;
      border: 0;
      background: transparent;
      color: #151413;
      display: grid;
      place-items: center;
      cursor: pointer;
    }

    .rw__icon::before {
      content: "";
      position: absolute;
      inset: 2px;
      border-radius: 999px;
      border: 1px solid currentColor;
      opacity: 0;
      transform: scale(.55);
      transition: transform .7s var(--rw-ease), opacity .4s;
      pointer-events: none;
    }

    .rw__icon:hover::before {
      opacity: .22;
      transform: scale(1);
    }

    .rw__icon svg {
      transition: transform .5s cubic-bezier(.2, 1.6, .4, 1), opacity .2s;
    }

    .rw__icon[data-rw-prev]:hover svg { transform: translateX(-4px); }
    .rw__icon[data-rw-next]:hover svg { transform: translateX(4px); }
    .rw__icon:active svg { transform: scale(.88); }

    .rw__icon:focus-visible {
      outline: 2px solid var(--rw-accent);
      outline-offset: 2px;
      border-radius: 4px;
    }

    .rw__auto .rw__icon-play,
    .rw__auto.is-playing .rw__icon-pause { display: inline-block; }

    .rw__auto .rw__icon-pause,
    .rw__auto.is-playing .rw__icon-play { display: none; }

    .rw__ticks {
      flex: 1;
      min-width: 0;
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .rw__tick {
      flex: 0 1 44px;
      min-width: 14px;
      height: 44px;
      padding: 0;
      border: 0;
      background: transparent;
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: flex-start;
      text-align: left;
      gap: 9px;
      color: #66625c;
      cursor: pointer;
      transition: flex-basis .8s cubic-bezier(.2, 1.25, .3, 1), color .3s;
    }

    .rw__tick[aria-current="true"] {
      flex: 0 0 190px;
      color: #151413;
    }

    .rw__tick:hover { color: #151413; }

    .rw__tick-bar {
      position: relative;
      width: 100%;
      height: 2px;
      overflow: hidden;
      background: color-mix(in srgb, #151413 14%, transparent);
      transition: transform .5s var(--rw-ease);
    }

    .rw__tick:hover .rw__tick-bar { transform: scaleY(1.5); }

    .rw__tick-bar::after {
      content: "";
      position: absolute;
      inset: 0;
      background: #151413;
      transform: scaleX(0);
      transform-origin: left;
      transition: transform 1s var(--rw-ease), opacity .4s, background-color .4s;
    }

    .rw__tick.is-past .rw__tick-bar::after {
      transform: scaleX(1);
      opacity: .35;
    }

    .rw__tick[aria-current="true"] .rw__tick-bar::after {
      transform: scaleX(1);
      opacity: 1;
      background: var(--rw-accent);
    }

    .rw__tick-label {
      font-size: var(--rw-label);
      letter-spacing: .12em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 100%;
      font-variant-numeric: tabular-nums;
    }

    .rw__tick-name { display: none; }

    .rw__tick[aria-current="true"] .rw__tick-name {
      display: inline;
      animation: rw-name-in 1.1s var(--rw-ease) .1s backwards;
    }

    @keyframes rw-name-in {
      from { opacity: 0; letter-spacing: .34em; }
      to { opacity: 1; letter-spacing: .12em; }
    }

    .rw__panel {
      position: relative;
      background: var(--rw-panel);
      min-width: 0;
      min-height: 0;
    }

    .rw__panel.has-rule { border-left: 1px solid var(--rw-line); }

    .rw__panel-inner {
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      min-height: 0;
    }

    .rw__panel-head {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      padding: 44px var(--rw-panel-pad) 18px;
    }

    .rw__panel-title {
      margin: 0;
      font-family: var(--rw-hf);
      font-weight: var(--rw-hw);
      font-size: var(--rw-ph);
      line-height: 1.1;
    }

    .rw__label {
      font-size: var(--rw-label);
      letter-spacing: .16em;
      text-transform: uppercase;
      color: var(--rw-muted);
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }

    .rw__label.is-anim {
      animation: rw-fade .8s var(--rw-ease);
    }

    @keyframes rw-fade {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }

    .rw__look-panel {
      display: flex;
      flex-direction: column;
      flex: 1 1 auto;
      min-height: 0;
    }

    .rw__mhead { display: none; }

    .rw__items {
      list-style: none;
      margin: 0;
      padding: 6px var(--rw-panel-pad) 20px;
      display: flex;
      flex-direction: column;
      overflow-y: auto;
      flex: 1 1 auto;
      min-height: 0;
      overscroll-behavior: contain;
      scrollbar-width: thin;
    }

    .rw__item {
      position: relative;
      display: grid;
      grid-template-columns: var(--rw-thumb) minmax(0, 1fr) 44px;
      column-gap: 18px;
      align-items: center;
      padding: 18px 0;
    }

    runway-section.has-dividers .rw__item { border-top: 1px solid var(--rw-line); }
    runway-section.has-dividers .rw__item:last-child { border-bottom: 1px solid var(--rw-line); }

    .rw__item::after {
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      bottom: -1px;
      height: 1px;
      background: var(--rw-accent);
      transform: scaleX(0);
      transform-origin: left;
      transition: transform .9s var(--rw-ease);
      pointer-events: none;
    }

    @media (hover: hover) {
      .rw__item:hover::after { transform: scaleX(1); }
      .rw__item:hover .rw__media img { transform: scale(1.07); }
    }

    .rw__item.is-hot::after { transform: scaleX(1); }

    .rw__tag {
      position: absolute;
      top: 11px;
      left: 8px;
      z-index: 2;
      display: flex;
      flex-direction: column;
      transform-origin: 10px 0;
      pointer-events: none;
    }

    .rw__tag::before {
      content: "";
      width: 1px;
      height: 11px;
      margin-left: 10px;
      background: color-mix(in srgb, var(--rw-text) 50%, transparent);
    }

    .rw__tag-text {
      display: inline-block;
      background: #151413;
      color: var(--rw-panel);
      font-size: 9px;
      font-weight: 600;
      letter-spacing: .14em;
      text-transform: uppercase;
      padding: 4px 6px;
      border-radius: 2px;
    }

    @media (hover: hover) {
      .rw__item:hover .rw__tag {
        animation: rw-swing 1.4s cubic-bezier(.3, .7, .4, 1);
      }
    }

    @keyframes rw-swing {
      0% { transform: rotate(0deg); }
      25% { transform: rotate(-16deg); }
      45% { transform: rotate(11deg); }
      65% { transform: rotate(-7deg); }
      82% { transform: rotate(4deg); }
      100% { transform: rotate(0deg); }
    }

    .rw__media {
      position: relative;
      display: block;
      aspect-ratio: 4 / 5;
      border-radius: var(--rw-thumb-radius, 0px);
      overflow: hidden;
      background: color-mix(in srgb, #151413 5%, #fff);
    }

    .rw__media img {
      display: block;
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 1.4s var(--rw-ease);
    }

    .rw__num {
      position: absolute;
      top: 6px;
      right: 6px;
      width: 20px;
      height: 20px;
      border-radius: 999px;
      background: rgb(255 255 255 / .9);
      color: #151413;
      font-size: 10px;
      font-weight: 600;
      line-height: 1;
      display: grid;
      place-items: center;
      font-variant-numeric: tabular-nums;
      transition: background-color .3s, color .3s, transform .45s cubic-bezier(.2, 1.6, .4, 1);
    }

    .rw__item.is-hot .rw__num,
    .rw__item:hover .rw__num {
      background: var(--rw-accent);
      color: var(--rw-on-accent);
      transform: scale(1.12);
    }

    .rw__info {
      display: flex;
      flex-direction: column;
      gap: 5px;
      min-width: 0;
    }

    .rw__type {
      font-size: var(--rw-label);
      letter-spacing: .14em;
      text-transform: uppercase;
      color: var(--rw-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .rw__name {
      align-self: flex-start;
      font-size: var(--rw-pt-size);
      font-weight: 500;
      line-height: 1.3;
      background: linear-gradient(currentColor, currentColor) 0 100% / 0 1px no-repeat;
      transition: background-size .7s var(--rw-ease);
    }

    .rw__name:hover { background-size: 100% 1px; }

    .rw__price {
      display
