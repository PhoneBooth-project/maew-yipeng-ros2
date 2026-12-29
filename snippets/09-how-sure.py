import re

# first, with the town running:
#   docker/in.sh ros2 topic echo --once --field pose.covariance /amcl_pose > out/book/09-cov.txt
text = open('/out/book/09-cov.txt').read().split('---')[0]
c = [float(v) for v in re.findall(r'[-+]?\d+\.?\d*(?:e[-+]?\d+)?', text)]
assert len(c) == 36                                  # a 6 x 6 table, written as one row
print(f'variance of x {c[0]:.3f} m2, of y {c[7]:.3f} m2')
print(f'AMCL doubts its place by {c[0] ** .5:.2f} m east-west, {c[7] ** .5:.2f} m north-south')
