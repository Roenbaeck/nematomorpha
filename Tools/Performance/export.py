"""Export a compact, shareable CSV of a set of device measurements."""
import csv
from pathlib import Path
import sys
from analyze import read, frames


def export(destination, paths):
    with open(destination, 'w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['run','target_fps','width','height','msaa','frame','since_start_s',
                         'scene_s','section','hand_focus','thermal','gpu_ms',
                         'draw_to_ready_ms','acquire_ms','cpu_to_commit_ms',
                         'display_interval_ms','draw_to_display_ms'])
        def ms(value):
            return round(value,5) if value is not None else ''
        for path in paths:
            report = read(path)
            raw = report['frames']
            for i, row in enumerate(frames(report)):
                s = raw[i]
                writer.writerow([
                    report['run'],report['targetFPS'],s['width'],s['height'],report['msaa'],i,
                    round(s['draw']-raw[0]['draw'],6), round(s['scene'],6), row['part'],
                    round(s['focus'],4), ('nominal','fair','serious','critical')[s['thermal']],
                    ms(row['gpu']),ms(row['ready']),ms(row['wait']),ms(row['cpu']),
                    ms(row['interval']),ms(row['latency'])])


if __name__ == '__main__':
    export(Path(sys.argv[1]), sys.argv[2:])
