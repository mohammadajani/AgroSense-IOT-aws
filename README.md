# AgroSense Ltd. | Module 5 submission

**Author** Mohammad husain ajani  
**GitHub** [github.com/mohammadajani](https://github.com/mohammadajani)

This prototype simulates soil moisture, air temperature, and relative humidity at two farms. The live deployment used AWS Asia Pacific (Sydney), `ap-southeast-2`.

## Submission contents

| Assignment deliverable | File or evidence |
| --- | --- |
| Cloud network architecture | [Architecture diagram](architecture.pdf) |
| Configured ingestion and code | [Node-RED flow](agrosense-flow.json), [Python Lambda handler](lambda_function.py), [AWS IoT rule](config/iot-rule.json), [MQTT capture](evidence/mqtt-two-farms.jpg) |
| Database with ingested sample | [Four live DynamoDB items](data/dynamodb-ingested-sample.json), [table settings](evidence/dynamodb-table.jpg) |
| Dashboard screenshots | [Full dashboard](evidence/dashboard-live.jpg), [dashboard and Node-RED](evidence/dashboard-and-node-red.jpg) |
| Development strategy | [Strategy report](development-strategy.pdf) |
| Project documentation and configuration | This README and [configuration files](config/) |
| Required datasets | [Simulated sensor data](data/sensor-readings.json) and [synthetic cloud monitoring log](data/cloud-monitoring-sample.json) |

The DynamoDB sample was transcribed from the live console results after the IoT rule was enabled. It contains two items per farm. The separate monitoring and sensor datasets are synthetic fixtures. The dashboard screenshots show simulated sensor data delivered through the live AWS pipeline.

## Reproduce the deployment

1. In AWS IoT Core, create Things `farm01-sensor01` and `farm02-sensor01`. Give each its own active X.509 certificate and attach the matching policy from `config/`. Replace `ACCOUNT_ID` in the policy templates with the AWS account ID. Download each device certificate and private key and use Amazon Root CA 1 for server verification.
2. Import `agrosense-flow.json` in Node-RED. Set both broker hostnames to the account's AWS IoT data endpoint in Sydney and keep port 8883. Each connection uses the corresponding Thing name as its MQTT client ID and its own certificate and key. Keep server verification enabled and set the TLS Server Name to the same hostname. The two Inject nodes run at 30-second intervals. The MQTT Out nodes use QoS 1.
3. Create `AgroSenseReadings` in DynamoDB using on-demand capacity. Use `deviceKey` (String) as the partition key and `sentAt` (String) as the sort key.
4. Create the Python Lambda function `AgroSenseIngest`, copy `lambda_function.py` into its code editor and deploy. Use handler `lambda_function.lambda_handler`. Keep the basic execution role for CloudWatch Logs and add the inline policy from `config/lambda-execution-policy.json` after substituting the account ID.
5. Create the enabled IoT rule `AgroSenseTelemetry` with the SQL and SQL version in `config/iot-rule.json`. In the AWS console, set a Lambda action targeting `AgroSenseIngest`. The console sets up invocation permission. When provisioning outside the console, grant `iot.amazonaws.com` invocation permission scoped to the rule ARN and account.
6. In the MQTT test client, subscribe to `agrosense/+/sensor01/telemetry` and deploy the Node-RED flow. Verify both topics receive JSON. Query DynamoDB by `farm01#sensor01` and `farm02#sensor01` to confirm current items from both farms.
7. Create a CloudWatch dashboard named `AgroSense-Live`. In **Actions → View/edit source**, paste `config/cloudwatch-dashboard.json`, apply the update, and save. The graphs use one-minute averages, with a one-minute sum for reporting activity.

## Data and monitoring

Telemetry uses the topic `agrosense/{farmId}/{deviceId}/telemetry` and contains an ISO 8601 UTC send time, temperature in °C, and soil moisture and humidity as percentages. The AWS IoT rule attaches identifiers from the topic and the rules-engine time in epoch milliseconds. Lambda stores the reading and publishes metrics in the `AgroSense` namespace under the `Farm` and `Device` dimensions.

Ingestion latency is rules-engine time minus send time and depends on clock synchronization. The dashboard reports readings received per minute for each farm. Two readings in a completed minute are expected during steady 30-second sampling. A sustained gap indicates telemetry has stopped arriving. These counts can include retries.

Keep the certificate private keys outside the submission. The flow export has placeholders for broker endpoints and uses local certificate configuration during deployment. The sample files can be reviewed independently of the running cloud resources.
