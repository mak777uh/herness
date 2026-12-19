//! D-137 / T-342: deterministic horizontal layered layout for the Goal Map
//! read-only «Карта связей» view. Pure geometry (no egui), so the visual
//! representation is unit-tested without screenshots. Same `GoalView` and
//! shared collapsed set as the tree; the goalmap.json schema is unchanged.

use crate::goal_map::GoalView;
use crate::taskqueue::QueueSummary;
use std::collections::{BTreeMap, BTreeSet};

pub const NODE_W: f32 = 164.0;
pub const NODE_H: f32 = 50.0;
/// Extra one-line queue status strip inside each node when the project queue
/// has any tasks. The same height is used for all nodes so layered geometry
/// and centering stay deterministic and never overlap.
pub const TASK_LINE_H: f32 = 16.0;
pub const H_GAP: f32 = 36.0;
pub const V_GAP: f32 = 8.0;
pub const LEVEL_W: f32 = NODE_W + H_GAP;
pub const LEAF_STEP: f32 = NODE_H + V_GAP;

#[derive(Clone, Debug, PartialEq)]
pub struct GraphNode {
    pub id: String,
    pub depth: usize,
    pub x: f32,
    pub y: f32,
    pub w: f32,
    pub h: f32,
    pub has_children: bool,
    pub collapsed: bool,
    pub hidden_children: usize,
    pub task_count: usize,
    pub queue: QueueSummary,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GraphEdge {
    pub parent: String,
    pub child: String,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct GoalGraphLayout {
    pub nodes: Vec<GraphNode>,
    pub edges: Vec<GraphEdge>,
    /// World-space extents (origin top-left).
    pub width: f32,
    pub height: f32,
    pub max_depth: usize,
}

impl GoalGraphLayout {
    pub fn node(&self, id: &str) -> Option<&GraphNode> {
        self.nodes.iter().find(|node| node.id == id)
    }
}

/// Deterministic layered left-to-right layout: depth chooses the column,
/// leaf subtrees get consecutive rows, parents are centered over the visible
/// span of their children. Collapsed branches occupy one row and report how
/// many direct children are hidden. Root is at x=0, depth 1 at x=LEVEL_W, ...
pub fn layout(view: &GoalView, collapsed: &BTreeSet<String>) -> GoalGraphLayout {
    layout_with_tasks(view, collapsed, &BTreeMap::new())
}

/// Same layered layout, plus a uniform +TASK_LINE_H node height whenever any
/// goal has queue tasks. Empty queues keep the exact T-342 geometry.
pub fn layout_with_tasks(
    view: &GoalView,
    collapsed: &BTreeSet<String>,
    summaries: &BTreeMap<String, QueueSummary>,
) -> GoalGraphLayout {
    let Some(root_id) = &view.root_id else {
        return GoalGraphLayout::default();
    };
    let has_tasks = summaries
        .values()
        .any(|summary| !summary.is_empty());
    let node_h = if has_tasks { NODE_H + TASK_LINE_H } else { NODE_H };
    let mut nodes: Vec<GraphNode> = Vec::new();
    let mut next_leaf_y = 0.0_f32;
    let mut max_depth = 0usize;

    fn place(
        view: &GoalView,
        id: &str,
        depth: usize,
        collapsed: &BTreeSet<String>,
        summaries: &BTreeMap<String, QueueSummary>,
        node_h: f32,
        next_leaf_y: &mut f32,
        max_depth: &mut usize,
        nodes: &mut Vec<GraphNode>,
    ) -> Option<f32> {
        let goal = view.node(id)?;
        *max_depth = (*max_depth).max(depth);
        let is_collapsed = collapsed.contains(id) && !goal.children.is_empty();
        let hidden_children = if is_collapsed { goal.children.len() } else { 0 };
        let mut child_ys: Vec<f32> = Vec::new();
        if !is_collapsed {
            for child in &goal.children {
                if let Some(y) = place(
                    view,
                    child,
                    depth + 1,
                    collapsed,
                    summaries,
                    node_h,
                    next_leaf_y,
                    max_depth,
                    nodes,
                ) {
                    child_ys.push(y);
                }
            }
        }
        let y = if child_ys.is_empty() {
            let y = *next_leaf_y;
            *next_leaf_y += node_h + V_GAP;
            y
        } else {
            (child_ys[0] + child_ys[child_ys.len() - 1]) / 2.0
        };
        nodes.push(GraphNode {
            id: id.to_string(),
            depth,
            x: depth as f32 * LEVEL_W,
            y,
            w: NODE_W,
            h: node_h,
            has_children: !goal.children.is_empty(),
            collapsed: is_collapsed,
            hidden_children,
            task_count: goal.current.task_refs.len(),
            queue: summaries.get(id).cloned().unwrap_or_default(),
        });
        Some(y)
    }

    place(
        view,
        root_id,
        0,
        collapsed,
        summaries,
        node_h,
        &mut next_leaf_y,
        &mut max_depth,
        &mut nodes,
    );
    if nodes.is_empty() {
        return GoalGraphLayout::default();
    }
    nodes.sort_by(|a, b| {
        a.depth
            .cmp(&b.depth)
            .then_with(|| a.y.total_cmp(&b.y))
            .then_with(|| a.id.cmp(&b.id))
    });
    let visible: BTreeSet<&str> = nodes.iter().map(|node| node.id.as_str()).collect();
    let mut edges: Vec<GraphEdge> = Vec::new();
    for node in &nodes {
        if let Some(goal) = view.node(&node.id) {
            if let Some(parent) = &goal.current.parent_id {
                if parent != root_id && visible.contains(parent.as_str()) {
                    edges.push(GraphEdge {
                        parent: parent.clone(),
                        child: node.id.clone(),
                    });
                } else if parent == root_id {
                    edges.push(GraphEdge {
                        parent: parent.clone(),
                        child: node.id.clone(),
                    });
                }
            }
        }
    }
    edges.sort_by(|a, b| {
        let ay = nodes
            .iter()
            .find(|n| n.id == a.child)
            .map(|n| n.y)
            .unwrap_or_default();
        let by = nodes
            .iter()
            .find(|n| n.id == b.child)
            .map(|n| n.y)
            .unwrap_or_default();
        ay.total_cmp(&by)
            .then_with(|| a.parent.cmp(&b.parent))
            .then_with(|| a.child.cmp(&b.child))
    });
    let width = (max_depth as f32) * LEVEL_W + NODE_W;
    let height = (next_leaf_y - V_GAP).max(node_h);
    GoalGraphLayout {
        nodes,
        edges,
        width,
        height,
        max_depth,
    }
}

/// Root → ... → selected id (inclusive), or empty if id is not in the view.
pub fn path_to(view: &GoalView, selected_id: &str) -> Vec<String> {
    let mut path: Vec<String> = Vec::new();
    let mut current = selected_id.to_string();
    let mut guard = 0usize;
    loop {
        let Some(node) = view.node(&current) else {
            return Vec::new();
        };
        path.push(current.clone());
        guard += 1;
        if guard > view.nodes.len() + 1 {
            return Vec::new();
        }
        match &node.current.parent_id {
            Some(parent) if view.nodes.contains_key(parent) => current = parent.clone(),
            _ => break,
        }
    }
    path.reverse();
    path
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::goal_map::{Author, GoalNode, GoalRevision, GoalStatus, GoalView};
    use std::collections::BTreeMap;

    fn revision(id: &str, revision: u32, parent: Option<&str>) -> GoalRevision {
        GoalRevision {
            goal_id: id.to_string(),
            revision,
            parent_id: parent.map(|s| s.to_string()),
            statement: id.to_string(),
            done_when: "done".to_string(),
            next_step: "next".to_string(),
            status: GoalStatus::Active,
            task_refs: vec![],
            evidence_refs: vec![],
            author: Author::Owner,
            at: "2026-12-18T19:00:00Z".to_string(),
            why: "test".to_string(),
        }
    }

    fn node(id: &str, parent: Option<&str>, children: Vec<&str>) -> GoalNode {
        let current = revision(id, 1, parent);
        GoalNode {
            history: vec![current.clone()],
            current,
            children: children.into_iter().map(|s| s.to_string()).collect(),
        }
    }

    fn sample_view() -> GoalView {
        let mut nodes = BTreeMap::new();
        nodes.insert("r".into(), node("r", None, vec!["a", "b"]));
        nodes.insert("a".into(), node("a", Some("r"), vec!["a1", "a2"]));
        nodes.insert("a1".into(), node("a1", Some("a"), vec![]));
        nodes.insert("a2".into(), node("a2", Some("a"), vec![]));
        nodes.insert("b".into(), node("b", Some("r"), vec!["b1"]));
        nodes.insert("b1".into(), node("b1", Some("b"), vec![]));
        GoalView {
            project_id: "main".into(),
            title: "test".into(),
            root_id: Some("r".into()),
            nodes,
            order: vec!["r".into(), "a".into(), "a1".into(), "a2".into(), "b".into(), "b1".into()],
        }
    }

    #[test]
    fn layered_layout_places_depth_in_columns_and_centers_parents() {
        let view = sample_view();
        let gradient = layout(&view, &BTreeSet::new());
        assert_eq!(gradient.nodes.len(), 6);
        assert_eq!(gradient.edges.len(), 5);
        assert_eq!(gradient.max_depth, 2);
        assert_eq!(gradient.width, 2.0 * LEVEL_W + NODE_W);
        let root = gradient.node("r").unwrap();
        let a = gradient.node("a").unwrap();
        let b = gradient.node("b").unwrap();
        let a1 = gradient.node("a1").unwrap();
        let a2 = gradient.node("a2").unwrap();
        let b1 = gradient.node("b1").unwrap();
        assert_eq!(root.depth, 0);
        assert_eq!(root.x, 0.0);
        assert_eq!(a.depth, 1);
        assert_eq!(a.x, LEVEL_W);
        assert_eq!(a1.depth, 2);
        assert_eq!(a1.x, 2.0 * LEVEL_W);
        assert_eq!(root.y, (a.y + b.y) / 2.0);
        assert_eq!(a.y, (a1.y + a2.y) / 2.0);
        assert_eq!(b.y, b1.y);
        assert!(a1.y + NODE_H + V_GAP <= a2.y + 0.01);
        assert!(a2.y + NODE_H + V_GAP <= b1.y + 0.01);
        assert_eq!(gradient.height, b1.y + NODE_H);
        assert_eq!(gradient.nodes.iter().filter(|n| n.depth == 2).count(), 3);
        assert!(gradient.nodes.iter().all(|n| n.w == NODE_W && n.h == NODE_H));
    }

    #[test]
    fn collapsed_branch_is_one_node_and_reports_hidden_direct_children() {
        let view = sample_view();
        let mut collapsed = BTreeSet::new();
        collapsed.insert("a".to_string());
        let graph = layout(&view, &collapsed);
        assert!(graph.node("a1").is_none());
        assert!(graph.node("a2").is_none());
        let a = graph.node("a").unwrap();
        assert!(a.collapsed);
        assert_eq!(a.hidden_children, 2);
        assert_eq!(graph.nodes.len(), 4);
        assert_eq!(graph.edges.len(), 3);
        assert!(!graph.edges.iter().any(|e| e.child == "a1" || e.child == "a2"));
        assert!(graph.edges.iter().any(|e| e.parent == "r" && e.child == "a"));

        collapsed.clear();
        collapsed.insert("r".to_string());
        let only_root = layout(&view, &collapsed);
        assert_eq!(only_root.nodes.len(), 1);
        assert_eq!(only_root.edges.len(), 0);
        assert_eq!(only_root.node("r").unwrap().hidden_children, 2);
        assert_eq!(only_root.max_depth, 0);
        assert_eq!(only_root.height, NODE_H);
    }

    #[test]
    fn path_to_selected_contains_full_root_chain() {
        let view = sample_view();
        assert_eq!(path_to(&view, "a2"), vec!["r", "a", "a2"]);
        assert_eq!(path_to(&view, "a"), vec!["r", "a"]);
        assert_eq!(path_to(&view, "r"), vec!["r"]);
        assert!(path_to(&view, "missing").is_empty());
    }

    #[test]
    fn t345_task_strip_grows_all_nodes_uniformly_without_overlap() {
        let view = sample_view();
        let collapsed = BTreeSet::new();
        let plain = layout(&view, &collapsed);
        assert!(plain.nodes.iter().all(|node| node.h == NODE_H));
        let mut summaries: BTreeMap<String, QueueSummary> = BTreeMap::new();
        let mut a = QueueSummary::default();
        a.running = 1;
        a.queued = 2;
        a.queued_numbers = vec![1, 2];
        summaries.insert("a".to_string(), a);
        let with_tasks = layout_with_tasks(&view, &collapsed, &summaries);
        assert_eq!(with_tasks.nodes.len(), plain.nodes.len());
        assert!(with_tasks
            .nodes
            .iter()
            .all(|node| node.h == NODE_H + TASK_LINE_H));
        assert_eq!(with_tasks.node("a").unwrap().queue.running, 1);
        assert_eq!(with_tasks.node("b").unwrap().queue.running, 0);
        // Leaf nodes in the same depth column must keep V_GAP air.
        let mut leaves: Vec<_> = with_tasks.nodes.iter().filter(|n| n.depth == 2).collect();
        leaves.sort_by(|a, b| a.y.total_cmp(&b.y));
        for pair in leaves.windows(2) {
            assert!(pair[0].y + pair[0].h + V_GAP <= pair[1].y + 0.01);
        }
        assert_eq!(with_tasks.height, with_tasks.node("b1").unwrap().y + NODE_H + TASK_LINE_H);
    }
}
