module.exports = {
  tabWidth: 4,
  singleQuote: false,
  printWidth: 100,
  overrides: [
    {
      files: ["*.yml", "*.yaml", "*.json", "*.cjs", "*.md"],
      options: {
        tabWidth: 2,
      },
    },
  ],
};
