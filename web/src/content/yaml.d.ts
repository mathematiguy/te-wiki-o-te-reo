// YAML files are turned into plain data at build time (the yaml plugin in vite.config.ts).
declare module '*.yaml' {
  const data: unknown;
  export default data;
}
