"""Offline brief preparation and explicitly operator-triggered WAN requests."""
import argparse
import json
import os
import shlex

from ecoiq_os.living_mizan_video import CLOUD_MODELS, demo_plan
from ecoiq_os.wan_video import WanClient, WanError, wan22_command


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    plan = sub.add_parser('plan', help='Prepare a synthetic storyboard or Remotion props; no network.')
    plan.add_argument('domain')
    plan.add_argument('formula')
    plan.add_argument('--props-only', action='store_true')
    local = sub.add_parser('wan22-command', help='Print the official local GPU command; never execute it.')
    local.add_argument('domain')
    local.add_argument('--checkpoint-dir', default='./Wan2.2-TI2V-5B')
    submit = sub.add_parser('submit', help='Submit a single potentially billable generic WAN B-roll job.')
    submit.add_argument('domain')
    submit.add_argument('--model', choices=CLOUD_MODELS, default=CLOUD_MODELS[0])
    submit.add_argument('--confirm-paid', action='store_true')
    poll = sub.add_parser('poll', help='Query a previously submitted task once.')
    poll.add_argument('task_id')
    args = parser.parse_args(argv)
    try:
        if args.command == 'plan':
            data = demo_plan(args.domain, args.formula)
            print(json.dumps(data['remotion_props'] if args.props_only else data, ensure_ascii=False, indent=2))
        elif args.command == 'wan22-command':
            print(shlex.join(wan22_command(args.domain, args.checkpoint_dir)))
        else:
            if args.command == 'submit' and not args.confirm_paid:
                raise WanError('Use --confirm-paid only after reviewing provider pricing.')
            client = WanClient(os.environ.get('ECOIQ_WAN_WORKSPACE', ''),
                               os.environ.get('ECOIQ_WAN_REGION', ''), os.environ.get('DASHSCOPE_API_KEY', ''))
            result = (client.submit(args.domain, args.model, confirm_paid=True) if args.command == 'submit'
                      else client.poll(args.task_id))
            print(json.dumps(result, indent=2))
    except (KeyError, ValueError, WanError) as exc:
        parser.exit(2, f'Living Mizan video: {exc}\n')


if __name__ == '__main__':
    main()
