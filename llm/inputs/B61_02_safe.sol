// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract MetaToken {
    address public immutable trustedForwarder;
    mapping(address => uint256) public balanceOf;

    constructor(address forwarder, uint256 supply) {
        trustedForwarder = forwarder;
        balanceOf[msg.sender] = supply;
    }

    function _msgSender() internal view returns (address sender) {
        if (msg.sender == trustedForwarder && msg.data.length >= 20) {
            assembly {
                sender := shr(96, calldataload(sub(calldatasize(), 20)))
            }
        } else {
            sender = msg.sender;
        }
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        address from = _msgSender();
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        return true;
    }

    function multicall(bytes[] calldata data) external {
        bool forwarded = msg.sender == trustedForwarder;
        address sender = _msgSender();
        for (uint256 i = 0; i < data.length; i++) {
            bytes memory call = forwarded ? abi.encodePacked(data[i], sender) : data[i];
            (bool ok, ) = address(this).delegatecall(call);
            require(ok);
        }
    }
}
