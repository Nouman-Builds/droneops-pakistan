# DroneOps RBAC + One-Time Delete Access

## Role matrix

| Action | Admin | Planner | Operator |
|---|---|---|---|
| View all modules | Yes | Yes | Yes |
| Create/edit/duplicate missions | Yes | Yes | No |
| Validate / assign drone / schedule / cancel mission | Yes | Yes | No |
| Waypoints add/edit/reorder, plan + recommendation | Yes | Yes | View/calculate only |
| Scenarios create/edit/analyze, locations add/edit | Yes | Yes | No |
| Quality cases/defects create/edit | Yes | Yes | No (can record runs) |
| Start/complete/fail mission | Yes | No | Yes |
| Simulator start/pause/resume/stop | Yes | No | Yes |
| Fleet create/edit/maintenance, users | Yes | No | No |
| **Delete anything** | **Yes** | **No — request** | **No — request** |

Delete covers: drone deactivate, waypoint, scenario, scenario location,
test case, defect. Enforced in the backend on every DELETE route —
hiding a button is never the only protection.

## One-time delete access (like Voltrix)

1. Planner/Operator clicks **Request delete** on the exact item.
2. Admin sees it under **Delete access** (bell, sidebar) with requester
   name/role and the item name, then **Approve once** or **Deny**.
3. Approved: that user sees **Delete (approved once)** on that item only.
4. After that one successful delete, access auto-revokes (status `used`).
   It never carries to another item. Denied users may request again.
5. Duplicate pending/approved requests for the same item are blocked.
6. Request, approve, deny and use are written to the audit log.

Demo: sign in as Planner, request delete on a scenario → sign in as
Admin, approve in the bell → back as Planner, delete it once → try
deleting another scenario: blocked again.

## Apply

Copy this pack over the `droneops-final-neat\droneops-pakistan` folder,
then commit and push. Vercel (frontend) and Railway (backend) redeploy
automatically; the new `access_requests` table is created on startup.
No new environment variables.
