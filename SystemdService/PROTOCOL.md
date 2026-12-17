# TThrottle communication protocol

## Purpose and background

BoincTasksTempReader enables BoincTasks to display CPU and GPU temperatures from Linux hosts by emulating the temperature-reporting messages of TThrottle, originally developed for Windows by Fred Efmer.

This document records the message format established through network captures, practical testing, a C++ message-construction routine supplied by Fred, and strings extracted from the BoincTasks executable. It is an implementation reference, not an official or complete protocol specification.

## Example message

The following example represents a Linux host with four reported CPU core temperatures, two NVIDIA GPUs and one AMD GPU:

```text
<TThrottle><HN:Inspiron-3847><PV 7.72><AC 0><TC 65.0><TG 41.0><TG 64.0><NV 2><NA 1><DC 100><DG 100><CT0 65><CT1 64><CT2 61><CT3 64><GT0 41><GT1 39><GT2 64.0><RSbiUjzTf><AA0><SC99><SG99><XC100><MC2><TThrottle>
```

Although the message resembles XML, it is **not valid XML**. Both delimiters are `<TThrottle>`, and fields use several different separator conventions. Preserve the established syntax when constructing messages. Temperatures in this example are in degrees Celsius.

## Message fields

The status column distinguishes source-confirmed fields from observed behavior and tentative interpretations.

| Field | Example | Description | Status |
| --- | --- | --- | --- |
| `HN:` | `<HN:Inspiron-3847>` | Hostname | Source-confirmed |
| `PV` | `<PV 7.72>` | Advertised TThrottle version | Observed |
| `AC` | `<AC 0>` | Meaning unknown | Unknown |
| `TC` | `<TC 65.0>` | Maximum reported CPU temperature | Observed |
| `TG` | `<TG 41.0>` | Maximum NVIDIA GPU temperature in this example | Inferred |
| `TG` | `<TG 64.0>` | Maximum AMD GPU temperature in this example | Inferred |
| `NV` | `<NV 2>` | NVIDIA GPU count | Observed |
| `NA` | `<NA 1>` | AMD GPU count | Observed |
| `DC` | `<DC 100>` | CPU throttle percentage; 100 apparently means unrestricted | Inferred |
| `DG` | `<DG 100>` | GPU throttle percentage; 100 apparently means unrestricted | Inferred |
| `CTn` | `<CT0 65>` | Individual CPU core temperature, indexed from zero | Observed |
| `GTn` | `<GT0 41>` | Individual GPU temperature, indexed from zero across vendors | Observed |
| `RS` | `<RSbiUjzTf>` | Seven-character token | Source-confirmed format; return behavior observed |
| `AA` | `<AA0>` | Automatic throttling enabled (1) or disabled (0) | Source-confirmed |
| `SC` | `<SC99>` | CPU temperature setpoint in Celsius | Source-confirmed |
| `SG` | `<SG99>` | GPU temperature setpoint in Celsius (first GPU setting) | Source-confirmed |
| `XC` | `<XC100>` | Maximum CPU throttle setting | Source-confirmed |
| `MC` | `<MC2>` | Minimum CPU throttle setting | Source-confirmed |
| `TX` | `<TX...>` | Additional text from TThrottle settings; purpose not established | Source-confirmed format |

### Request token

The Linux implementation returns the token supplied by BoincTasks in the `RS` field. Fred's Windows message-construction routine generates a seven-character random string for this field. The complete token exchange and validation rules have not been established; preserve the existing Linux implementation's behavior.

## GPU numbering

BOINC uses separate device numbering for each GPU vendor. In the observed TThrottle message, NVIDIA temperatures appear first, followed by AMD temperatures in a single sequence.

| Vendor | BOINC device | Message field | Temperature |
| --- | --- | --- | ---: |
| NVIDIA | d0 | `GT0` | 41 °C |
| NVIDIA | d1 | `GT1` | 39 °C |
| AMD | d0 | `GT2` | 64 °C |

For this layout, an NVIDIA device uses its BOINC device index directly; an AMD device uses its BOINC device index plus the NVIDIA GPU count.

Temperature readings must be mapped to BOINC device order before constructing the message. The order reported by `nvidia-smi` or `sensors` is not necessarily the order used by BOINC. PCI bus addresses can be used to establish device identity.

The two `TG` fields in the example appear to represent separate vendor maxima. The precise handling of repeated `TG` fields by BoincTasks has not been established.

## Throttling and compatibility

TThrottle can regulate CPU and GPU workloads based on temperature. BoincTasksTempReader reports temperatures and does not implement TThrottle's automatic throttling behavior.

The existing Linux message uses the following settings:

```text
<DC 100><DG 100>
<AA0><SC99><SG99><XC100><MC2>
```

These are message values, not commands that configure Linux GPU or CPU throttling. In particular, `SC99` and `SG99` do not establish safe hardware operating temperatures.

Practical testing showed that omitting fields from the established message can cause BoincTasks to display `??` instead of temperatures. The minimum required field set has not been determined. Retain the working field sequence and values unless changes have been tested.

Fred's routine also appends a `TX` field before the final delimiter. The working Linux example above does not include it, so it is not required for that tested message.

## Intel GPU support

Intel GPU temperature reporting has not been implemented or verified.

Strings extracted from the examined BoincTasks executable include the following parser tags and diagnostic format:

```text
<NV
<NA
NV: %d, NA: %d, CpuMax: %.1f, GpuMax: %.1f
```

No corresponding Intel count tag was found in the examined strings. This suggests that the examined version may not support Intel GPU temperature mapping through this protocol, but does not prove that support is absent.

A hypothetical `<NI 1>` field and additional `GTn` temperature are not established protocol features. Before implementing Intel support, confirm the expected format with the BoincTasks developer or capture a message from a TThrottle installation that actually reports Intel GPU temperatures. Obtaining an Intel GPU temperature under Linux is a separate problem from transmitting and displaying it in BoincTasks.

## Acknowledgments and sources

Thanks to Fred Efmer, creator of BoincTasks and TThrottle, for supplying the C++ message-construction routine `CDlgPreference::OnDlgProgramsBoincTasksString` as a reference during development of the Linux implementation.

This documentation is based on that routine, the project's original network-monitoring notes, observed interoperability, and executable string inspection. The original C++ source is not reproduced here. Unknown fields and unverified interpretations are intentionally identified rather than presented as official protocol definitions.
