import { describe, expect, it } from 'vitest';
import {
  buildStructuredNodeTree,
  StructuredContentError,
  type StructuredContentNode
} from './content-tree';

function node(overrides: Partial<StructuredContentNode> & Pick<StructuredContentNode, 'id'>): Record<string, unknown> {
  return {
    id: overrides.id,
    block_id: overrides.block_id ?? 'block-1',
    parent_node_id: overrides.parent_node_id ?? null,
    node_order_path: overrides.node_order_path ?? '000001',
    node_type: overrides.node_type ?? 'text',
    source_marker: overrides.source_marker ?? 'text',
    text_content: overrides.text_content ?? null,
    attributes: overrides.attributes ?? {},
    raw_value: overrides.raw_value ?? null,
    source_order: overrides.source_order ?? 1
  };
}

describe('structured scripture content tree', () => {
  it('rebuilds nested footnote and span nodes without changing source order', () => {
    const input = [
      node({ id: 'text-1', text_content: 'In the ' }),
      node({ id: 'span-1', parent_node_id: null, node_type: 'span', source_marker: 'bd', source_order: 2 }),
      node({ id: 'text-2', parent_node_id: 'span-1', text_content: 'beginning', source_order: 3 }),
      node({ id: 'note-1', node_type: 'footnote', source_marker: 'f', source_order: 4 }),
      node({ id: 'note-text', parent_node_id: 'note-1', text_content: 'A source footnote.', source_order: 5 })
    ];

    const tree = buildStructuredNodeTree(input);
    expect(tree.map((item) => item.id)).toEqual(['text-1', 'span-1', 'note-1']);
    expect(tree[1].children[0].text_content).toBe('beginning');
    expect(tree[2].node_type).toBe('footnote');
    expect(tree[2].children[0].text_content).toBe('A source footnote.');
  });

  it('rejects duplicate IDs and dangling parent references', () => {
    expect(() => buildStructuredNodeTree([
      node({ id: 'same' }),
      node({ id: 'same', source_order: 2 })
    ])).toThrow(StructuredContentError);

    expect(() => buildStructuredNodeTree([
      node({ id: 'orphan', parent_node_id: 'missing' })
    ])).toThrow(/missing parent/i);
  });

  it('rejects cycles and nodes without a root', () => {
    expect(() => buildStructuredNodeTree([
      node({ id: 'a', parent_node_id: 'b', source_order: 1 }),
      node({ id: 'b', parent_node_id: 'a', source_order: 2 })
    ])).toThrow(/cycle|connected to a root/i);
  });

  it('retains marker attributes, text and raw values', () => {
    const tree = buildStructuredNodeTree([
      node({
        id: 'milestone',
        node_type: 'milestone',
        source_marker: 'v',
        attributes: { number: '3', style: 'v' },
        raw_value: '3'
      })
    ]);

    expect(tree[0].attributes).toEqual({ number: '3', style: 'v' });
    expect(tree[0].raw_value).toBe('3');
    expect(tree[0].source_marker).toBe('v');
  });
});
