// From the book "AI Agents, Step by Step", Volume 1
// by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
// What the MCP Client Tool node asks for, read from the copy of n8n
// installed on this PC rather than from a documentation page.
//
// Section 16.6. Appendix B records that n8n's current documentation
// describes an "SSE Endpoint" field while Chapter 10 saw "Server
// Transport" with an HTTP Streamable option, and reads the difference
// as the page documenting a later release. This prints the node's own
// property list, with the node versions each field belongs to, which
// answers the question from the installed files.
//
//   node ch16_n8n_node.js <path to the n8n folder>
//
// The node file is inside @n8n/n8n-nodes-langchain, which n8n installs
// as a dependency of its own.
const path = require('path');

const root = process.argv[2] || path.join(__dirname, '..', 'n8n');
const nodes = path.join(root, 'node_modules', '@n8n',
                        'n8n-nodes-langchain', 'dist', 'nodes');
const file = path.join(nodes, 'mcp', 'McpClientTool',
                       'McpClientTool.node.js');

const module_ = require(file);
const Node = Object.values(module_).find((x) => typeof x === 'function');
const node = new Node();
const top = node.description;
const versions = [].concat(top.version);
console.log('node:', top.name);
console.log('node versions:', versions.join(', '),
            ' default:', top.defaultVersion);
console.log('credential types:',
            (top.credentials || []).map((c) => c.name).join(', '));

for (const property of top.properties || []) {
  const shown = property.displayOptions && property.displayOptions.show;
  const when = shown && shown['@version']
    ? '  shown for node versions ' + JSON.stringify(shown['@version'])
    : '';
  const choices = (property.options || [])
    .map((o) => o.value).filter((v) => v !== undefined);
  console.log(' ', property.name, '|', property.type,
              '| default', JSON.stringify(property.default),
              choices.length ? '| choices ' + choices.join(', ') : '');
  if (when) console.log('   ', when.trim());
}
