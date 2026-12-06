import { PERMISSION_COLUMNS } from '../permissions'
import type { UserRow } from '../permissions'

export function UsuariasTabla({ users }: { users: UserRow[] }) {
  return (
    <div className="scroll">
      <table className="tbl tbl--web">
        <thead>
          <tr>
            <th className="l" scope="col">Usuaria</th>
            <th className="l" scope="col">Rol</th>
            {PERMISSION_COLUMNS.map((column) => (
              <th key={column} scope="col">{column}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {users.map((user) => (
            <tr key={user.name}>
              <td className={user.disabled ? 'muted' : undefined}>{user.name}</td>
              <td className={user.disabled ? 'l muted' : 'l'}>{user.role}</td>
              {user.permissions.map((value, index) => (
                <td key={PERMISSION_COLUMNS[index]}>{value}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
