declare module 'plotly.js-basic-dist-min' {
  const plot: {
    react: (
      div: HTMLElement,
      data: unknown[],
      layout: object,
      options: object,
    ) => Promise<void>
    purge: (div: HTMLElement) => void
    relayout: (div: HTMLElement, layout: object) => void
  }
  export default plot
}
