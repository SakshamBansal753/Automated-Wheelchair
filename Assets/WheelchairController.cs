using UnityEngine;

public class WheelchairController : MonoBehaviour
{
    public float moveSpeed = 2.5f;
    public float acceleration = 8f;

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

        if (udp.lastCommand == "FORWARD")
        {
            desiredVelocity = transform.forward * moveSpeed;
        }

        // Smooth acceleration, NO side force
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