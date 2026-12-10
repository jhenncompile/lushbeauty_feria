/// Fechas del salón (Bolivia, UTC−4 sin horario de verano).
library;

DateTime boliviaTime(DateTime moment) => moment.toUtc().subtract(const Duration(hours: 4));

String _two(int n) => n.toString().padLeft(2, '0');

/// «2026-12-09», como lo pide el API.
String apiDay(DateTime moment) {
  final d = boliviaTime(moment);
  return '${d.year}-${_two(d.month)}-${_two(d.day)}';
}

/// «2026-12-09» → «09/12/2026».
String showDay(String day) => day.split('-').reversed.join('/');

String showTime(DateTime moment) {
  final d = boliviaTime(moment);
  return '${_two(d.day)}/${_two(d.month)} ${_two(d.hour)}:${_two(d.minute)}';
}
