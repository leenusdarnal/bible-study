export type StructuredContentNode = {
  id: string;
  block_id: string;
  parent_node_id: string | null;
  node_order_path: string;
  node_type: string;
  source_marker: string;
  text_content: string | null;
  attributes: Record<string, unknown>;
  raw_value: string | null;
  source_order: number;
  children: StructuredContentNode[];
};

export class StructuredContentError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'StructuredContentError';
  }
}

/**
 * Rebuilds the converter's loss-preserving flat node list into a safe tree.
 * The original node values and source order are retained; only the children
 * arrays are reconstructed from parent_node_id.
 */
export function buildStructuredNodeTree(input: unknown): StructuredContentNode[] {
  if (!Array.isArray(input)) {
    throw new StructuredContentError('Chapter content nodes must be an array.');
  }

  const nodes = new Map<string, StructuredContentNode>();
  const ordered: StructuredContentNode[] = [];

  for (const value of input) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      throw new StructuredContentError('Chapter content contains an invalid node.');
    }
    const row = value as Record<string, unknown>;
    const id = row.id;
    const blockId = row.block_id;
    const parentId = row.parent_node_id;
    const nodePath = row.node_order_path;
    const nodeType = row.node_type;
    const marker = row.source_marker;
    const sourceOrder = row.source_order;

    if (
      typeof id !== 'string' ||
      !id ||
      typeof blockId !== 'string' ||
      !blockId ||
      (parentId !== null && typeof parentId !== 'string') ||
      typeof nodePath !== 'string' ||
      typeof nodeType !== 'string' ||
      typeof marker !== 'string' ||
      typeof sourceOrder !== 'number' ||
      !Number.isSafeInteger(sourceOrder) ||
      sourceOrder < 1
    ) {
      throw new StructuredContentError('Chapter content node metadata is invalid.');
    }
    if (nodes.has(id)) {
      throw new StructuredContentError('Chapter content contains duplicate node IDs.');
    }
    if (row.text_content !== null && row.text_content !== undefined && typeof row.text_content !== 'string') {
      throw new StructuredContentError('Chapter content node text is invalid.');
    }
    if (row.attributes !== undefined && (!row.attributes || typeof row.attributes !== 'object' || Array.isArray(row.attributes))) {
      throw new StructuredContentError('Chapter content node attributes are invalid.');
    }

    const node: StructuredContentNode = {
      id,
      block_id: blockId,
      parent_node_id: parentId as string | null,
      node_order_path: nodePath,
      node_type: nodeType,
      source_marker: marker,
      text_content: (row.text_content as string | null | undefined) ?? null,
      attributes: (row.attributes as Record<string, unknown> | undefined) ?? {},
      raw_value: (row.raw_value as string | null | undefined) ?? null,
      source_order: sourceOrder,
      children: []
    };
    nodes.set(id, node);
    ordered.push(node);
  }

  const roots: StructuredContentNode[] = [];
  for (const node of ordered) {
    if (node.parent_node_id === null) {
      roots.push(node);
      continue;
    }
    const parent = nodes.get(node.parent_node_id);
    if (!parent) {
      throw new StructuredContentError('Chapter content node references a missing parent.');
    }
    if (parent.block_id !== node.block_id) {
      throw new StructuredContentError('Chapter content node belongs to a different parent block.');
    }
    if (parent.id === node.id) {
      throw new StructuredContentError('Chapter content node cannot parent itself.');
    }
    parent.children.push(node);
  }

  const visited = new Set<string>();
  const active = new Set<string>();
  const visit = (node: StructuredContentNode): void => {
    if (active.has(node.id)) {
      throw new StructuredContentError('Chapter content contains a parent cycle.');
    }
    if (visited.has(node.id)) return;
    active.add(node.id);
    for (const child of node.children) visit(child);
    active.delete(node.id);
    visited.add(node.id);
  };
  for (const root of roots) visit(root);

  if (visited.size !== ordered.length) {
    throw new StructuredContentError('Chapter content contains nodes that are not connected to a root.');
  }

  return roots;
}
