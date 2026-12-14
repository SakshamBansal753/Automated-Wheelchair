using UnityEngine;

public class WheelchairController1 : MonoBehaviour
{
    public float moveSpeed = 2.5f;
    public float acceleration = 8f;

    // Turning speed in degrees per second
    public float turnSpeed = 60f;

    private Rigidbody rb;
    private UDPReceiver udp;

    void Start()
    {
        rb = GetComponent<Rigidbody>();
        udp = GetComponent<UDPReceiver>();
    }

    void FixedUpdate()
    {
        Vector3 desiredVelocity = Vector3.zero;

        // =========================
        // FORWARD
        // =========================
        if (udp.lastCommand == "FORWARD")
        {
            desiredVelocity = transform.forward * moveSpeed;
        }

        // =========================
        // LEFT
        // Forward + turn left
        // =========================
        else if (udp.lastCommand == "LEFT")
        {
            desiredVelocity = transform.forward * moveSpeed;

            Quaternion turnRotation =
                Quaternion.Euler(0f, -turnSpeed * Time.fixedDeltaTime, 0f);

            rb.MoveRotation(rb.rotation * turnRotation);
        }

        // =========================
        // RIGHT
        // Forward + turn right
        // =========================
        else if (udp.lastCommand == "RIGHT")
        {
            desiredVelocity = transform.forward * moveSpeed;

            Quaternion turnRotation =
                Quaternion.Euler(0f, turnSpeed * Time.fixedDeltaTime, 0f);

            rb.MoveRotation(rb.rotation * turnRotation);
        }

        // =========================
        // STOP
        // =========================
        else if (udp.lastCommand == "STOP")
        {
            desiredVelocity = Vector3.zero;
        }

        // =========================
        // EXISTING SMOOTH ACCELERATION
        // =========================

        Vector3 velocity = rb.linearVelocity;

        Vector3 target = new Vector3(
            desiredVelocity.x,
            velocity.y,
            desiredVelocity.z
        );

        rb.linearVelocity = Vector3.Lerp(
            velocity,
            target,
            acceleration * Time.fixedDeltaTime
        );
    }
}